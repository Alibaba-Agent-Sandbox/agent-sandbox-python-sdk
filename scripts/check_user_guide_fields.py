"""Check documented resource inputs, response fields and Python data method parameters."""
from __future__ import annotations

import argparse
import ast
import re
from pathlib import Path

from check_user_guide_parity import (
    data_methods, guide_files, method_pages, method_sections, normalize, python_control_methods, resources,
)

# These declared controls have no corresponding operation/parameter on the current service.
# Preview guide tables list inputs a user can actually send. The target edition accepts these fields.
CURRENT_UNAVAILABLE = {
    'sandbox.create': {'client_token', 'idle_timeout', 'paused_retention', 'resource_tags'},
    'sandbox.update': {'idle_timeout', 'volume_mounts'},
    'template.create': {'client_token'},
    'snapshot.create': {'client_token', 'snapshot_retention'},
}
# In Go the context supplies a call deadline, WithAPIHeaders configures a client view,
# and a single DataConnection supplies the named binding options that Python exposes directly.
BINDING = {'envd_url', 'envd_direct_url', 'envd_version', 'logger', 'proxy'}
TRANSPORT = {'request_timeout', 'api_headers'}
PLURALS = {'apikey':'apikeys','quota':'quotas','sandbox':'sandboxes','snapshot':'snapshots',
           'team':'teams','template':'templates','volume':'volumes','customdomain':'customdomains'}


def model_fields(python):
    src = python / 'src/agent_sandbox_sdk'
    nodes = ast.parse((src / '_models.py').read_text()).body
    catalog = src / '_team_key_resources.py'
    if catalog.exists():
        nodes.extend(ast.parse(catalog.read_text()).body)
    classes = {}
    for cls in nodes:
        if not isinstance(cls, ast.ClassDef):
            continue
        if not any(isinstance(base, ast.Name) and base.id == 'CloudInfo' for base in cls.bases):
            if not any(isinstance(tag, ast.Call) and isinstance(tag.func, ast.Name)
                       and tag.func.id == 'dataclass' for tag in cls.decorator_list):
                continue
        fields = {}
        for node in cls.body:
            if not isinstance(node, ast.AnnAssign) or not isinstance(node.target, ast.Name) or node.target.id == 'api_metadata':
                continue
            annotation = node.annotation
            hint = str(annotation.value) if isinstance(annotation, ast.Constant) else ast.unparse(annotation)
            fields[node.target.id] = hint
        classes[cls.name] = fields
    return classes


def declared(python):
    owners = {}
    for method, fn in python_control_methods(python):
        args = {a.arg for a in (*fn.args.posonlyargs, *fn.args.args, *fn.args.kwonlyargs)} - {'cls', 'self'}
        result = fn.returns
        if isinstance(result, ast.Subscript) and isinstance(result.slice, ast.Tuple):
            result = result.slice.elts[-1]  # CloudPaginator[Item, Page]
        name = ast.unparse(result)
        owners[method] = (args, 'SandboxConnectionResult' if name == 'Self' else name)
    return owners


def table_rows(section, title):
    """Read a named table's left column without confusing type unions or code fences for cells."""
    active = False
    fenced = False
    for line in section.splitlines():
        if line.startswith('```'):
            fenced = not fenced
        if fenced or not line.startswith('|'):
            active = False
            continue
        first = line[1:].split('|', 1)[0].strip()
        if first == title:
            active = True
        elif active:
            # Grouped rows can document two names in distinct inline-code spans.
            for name in re.findall(r'`([^`]+)`', first):
                cells = line.split('|')
                yield name, cells[3].strip() if len(cells) > 3 else ''



def response_path(value, method, language):
    """Compare business fields on a page/receipt, retaining each nested object path."""
    value = re.sub(r"""\[['"](\w+)['"]\]""", r".\1", value)
    if not re.fullmatch(r'[\w.\[\]]+', value):
        return None
    segments = [normalize(s) for s in re.findall(r'\w+', value.replace('[i]','[]'))]
    if language == 'python':
        if segments[:2] == ['sb','result']:
            segments = segments[2:]
        elif segments[:1] in (['sb'], ['pages']):  # Python handle and paginator mechanics
            return None
        elif segments[:1] in (['result'], ['page'], ['info']):
            segments = segments[1:]
        elif segments[:1] == ['s']:
            segments[0] = 'sandbox'
        elif segments[:1] == ['item']:
            segments[0] = PLURALS[method.split('.')[0]]
    elif segments[:1] == ['page']:
        segments = segments[1:]
    if not segments or segments[0] in {'apimetadata','responsemetadata'}:
        return None  # The paired guide check also verifies each operation's actual RequestID path.
    return '.'.join(segments)


def missing_model_fields(models, name, observed, unavailable, prefix='', chain=()):
    """Check reachable response members, stopping below always-absent preview objects."""
    missing = set()
    if name not in models or name in chain:
        return missing
    for field, hint in models[name].items():
        path = prefix + normalize(field)
        if path not in observed:
            missing.add(path)
        if path in unavailable:
            continue
        nested = next((t for t in re.findall(r'\w+', hint) if t in models), None)
        if nested:
            missing.update(missing_model_fields(models, nested, observed, unavailable,
                                                path+'.', (*chain,name)))
    return missing


def compare(python, go):
    methods = resources(python, go)
    data, _, _ = data_methods(go)
    reference = {}
    for language, repo in [('python', python), ('go', go)]:
        located = method_sections(method_pages(guide_files(repo)), methods | data.keys())
        reference[language] = {method: block for method, (_, block) in located.items()}
    errors = []
    preview = (python / 'specs/preview-control-extensions.json').is_file()
    split_python = (python / 'docs/sandbox.md').is_file()
    if split_python:
        for method, parameters in sorted(data.items()):
            section = reference['python'].get(method, '')
            documented = {name for name, _ in table_rows(section, '入参')}
            if missing := parameters - documented:
                errors.append(f'python {method} input rows missing {sorted(missing)}')
    models = model_fields(python)
    for method, (arguments, result_type) in sorted(declared(python).items()):
        py_expected = arguments - TRANSPORT
        if preview:
            py_expected -= CURRENT_UNAVAILABLE.get(method, set())
        go_expected = py_expected - BINDING
        if py_expected & BINDING:
            go_expected.add('connection')
        paths = {}
        response_conditions = {}
        conditions = {}
        for language, expected in [('python', py_expected), ('go', go_expected)]:
            block = reference[language].get(method, '')
            conditions[language] = {normalize(v): condition for v, condition in table_rows(block, '入参')
                                    if re.fullmatch(r'\w+', v)}
            documented = set(conditions[language])
            if language == 'python' and split_python:
                expected = expected | (arguments & TRANSPORT)
            expected = {normalize(v) for v in expected}
            missing = expected - documented
            client_options = TRANSPORT | ({'ctx'} if language == 'go' else set())
            extra = documented - expected - {normalize(v) for v in client_options}
            if missing or extra:
                errors.append(f'{language} {method} input rows missing {sorted(missing)}, extra {sorted(extra)}')
            response_conditions[language] = {
                path: condition for row, condition in table_rows(block, '出参字段')
                if (path := response_path(row, method, language))
            }
            paths[language] = set(response_conditions[language])
        for path in sorted(paths['python'] & paths['go']):
            # Python makes an empty extras mapping available even when Go leaves the map nil.
            if path.split('.')[-1] == 'extrafields':
                continue
            presence = {response_conditions[language][path] for language in ('python', 'go')}
            if presence == {'必返', '可缺'}:
                errors.append(f'{method} {path}: required/optional response conditions differ')
        for field in sorted(conditions['python'].keys() & conditions['go'].keys()):
            if conditions['python'][field] != conditions['go'][field]:
                errors.append(f'{method} {field}: required/optional conditions differ')
        # The two guides use different type-zero conventions. The Python column explicitly
        # identifies preview parents that the operation never returns, including HTTP 204 receipts.
        unavailable = set()
        if preview:
            for row, condition in table_rows(reference['python'].get(method,''), '出参字段'):
                if '始终' in condition or condition in {'为 `UNSET`', '为 `None`', 'HTTP 204 时为 `UNSET`'}:
                    unavailable.add(response_path(row,method,'python'))
        for language, observed in paths.items():
            absent = missing_model_fields(models, result_type, observed, unavailable)
            if absent:
                errors.append(f'{language} {method} response {result_type} missing {sorted(absent)}')
        if paths['python'] != paths['go']:
            errors.append(f"{method} response rows only in Python {sorted(paths['python']-paths['go'])}, "
                          f"only in Go {sorted(paths['go']-paths['python'])}")
    return errors


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('python', type=Path)
    parser.add_argument('go', type=Path)
    args = parser.parse_args()
    issues = compare(args.python, args.go)
    if issues:
        raise SystemExit('\n'.join(issues))
    print('Documented control fields and checked data parameters match the public interfaces.')
