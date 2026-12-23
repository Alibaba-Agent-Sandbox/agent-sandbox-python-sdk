"""Compare actual control parameters and public response paths in a same-version pair of guides."""
from __future__ import annotations

import argparse
import ast
import json
import re
from pathlib import Path

from check_user_guide_parity import guide_files, normalize, resources, resource_page, sections

# These declared controls have no corresponding operation/parameter on the current service.
# Preview guide tables list inputs a user can actually send. The target edition accepts these fields.
CURRENT_UNAVAILABLE = {
    'team.create': {'qos'}, 'team.list': {'qos'}, 'team.update': {'qos'},
    'sandbox.create': {'client_token', 'idle_timeout', 'paused_retention', 'resource_tags'},
    'sandbox.list': {'resource_tags'}, 'sandbox.update': {'idle_timeout', 'volume_mounts'},
    'template.create': {'client_token'}, 'template.update': {'qos'},
    'snapshot.create': {'client_token', 'snapshot_retention'},
}
# In Go the context supplies a call deadline, WithAPIHeaders configures a client view,
# and a single DataConnection supplies the named binding options that Python exposes directly.
BINDING = {'envd_url', 'envd_direct_url', 'envd_version', 'logger', 'proxy'}
TRANSPORT = {'request_timeout', 'api_headers'}
PLURALS = {'apikey':'apikeys','quota':'quotas','sandbox':'sandboxes','snapshot':'snapshots',
           'team':'teams','template':'templates','volume':'volumes','customdomain':'customdomains'}


def model_fields(python):
    model = ast.parse((python / 'src/agent_sandbox_sdk/_models.py').read_text())
    classes = {}
    for cls in model.body:
        if not isinstance(cls, ast.ClassDef):
            continue
        if not any(isinstance(base, ast.Name) and base.id == 'CloudInfo' for base in cls.bases):
            if not any(isinstance(tag, ast.Call) and isinstance(tag.func, ast.Name)
                       and tag.func.id == 'dataclass' for tag in cls.decorator_list):
                continue
        fields = {}
        for node in cls.body:
            if not isinstance(node, ast.AnnAssign) or not isinstance(node.target, ast.Name):
                continue
            annotation = node.annotation
            hint = str(annotation.value) if isinstance(annotation, ast.Constant) else ast.unparse(annotation)
            fields[node.target.id] = hint
        classes[cls.name] = fields
    return classes


def declared(python):
    module = ast.parse((python / 'src/agent_sandbox_sdk/_resources.py').read_text())
    owners = {}
    for cls in module.body:
        if not isinstance(cls, ast.ClassDef) or cls.name.startswith('Async'):
            continue
        for fn in cls.body:
            if not isinstance(fn, ast.FunctionDef) or fn.name.startswith('_'):
                continue
            args = {a.arg for a in (*fn.args.posonlyargs, *fn.args.args, *fn.args.kwonlyargs)} - {'cls', 'self'}
            result = fn.returns
            if isinstance(result, ast.Subscript) and isinstance(result.slice, ast.Tuple):
                result = result.slice.elts[-1]  # CloudPaginator[Item, Page]
            name = ast.unparse(result)
            owners[normalize(f'{cls.name}.{fn.name}')] = (args, 'SandboxConnectionResult' if name == 'Self' else name)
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


def target_required(python):
    """Obtain mandatory response members from the input OpenAPI, independently of generated models."""
    spec = json.loads((python / 'specs/control-2026-12-15.json').read_text())
    regional = json.loads((python / 'specs/regional-operations-2026-08-20.json').read_text())
    spec['paths'].update(regional['paths'])
    definitions = {**spec['components']['schemas'], **regional['schemas']}
    operations = {op['operationId']: op for route in spec['paths'].values()
                  for op in route.values() if isinstance(op, dict) and 'operationId' in op}
    projections = {'GetSandbox': 'sandbox', 'UpdateSandbox': 'sandbox', 'AllocateSandboxL4Endpoint': 'endpoint'}

    def shapes(shape, trail=()):
        if '$ref' in shape:
            key = shape['$ref'].split('/')[-1]
            if key not in trail:
                yield from shapes(definitions[key], (*trail,key))
        for child in shape.get('allOf', []):
            yield from shapes(child, trail)
        yield shape

    def walk(shape, path=()):
        out = set()
        for obj in shapes(shape):
            properties = obj.get('properties', {})
            out.update('.'.join((*path,normalize(k))) for k in obj.get('required', [])
                       if not any(part.get('writeOnly') for part in shapes(properties.get(k, {}))))
            for name, child in properties.items():
                if not any(part.get('writeOnly') for part in shapes(child)):
                    out.update(walk(child, (*path,normalize(name))))
            if 'items' in obj:
                out.update(walk(obj['items'], path))
            for union in ('anyOf', 'oneOf'):
                if obj.get(union):
                    # A field is unconditionally required only if every variant requires it.
                    out.update(set.intersection(*(walk(member, path) for member in obj[union])))
        return out

    results = {}
    module = ast.parse((python / 'src/agent_sandbox_sdk/_resources.py').read_text())
    for cls in module.body:
        if not isinstance(cls, ast.ClassDef) or cls.name.startswith('Async'):
            continue
        for fn in cls.body:
            if not isinstance(fn, ast.FunctionDef) or fn.name.startswith('_'):
                continue
            action = next(n.value for n in ast.walk(fn) if isinstance(n, ast.Constant)
                          and isinstance(n.value,str) and n.value in operations)
            shapes_by_status = [entry['content']['application/json']['schema']
                                for status, entry in operations[action]['responses'].items()
                                if status.isdigit() and 200 <= int(status) < 300]
            must = set.intersection(*(walk(shape) for shape in shapes_by_status))
            if action in projections:
                prefix = projections[action] + '.'
                must = {name.removeprefix(prefix) for name in must if name.startswith(prefix)}
            results[normalize(cls.name+'.'+fn.name)] = must
    return results


def compare(python, go):
    methods = resources(python, go)
    reference = {}
    for lang, repo in [('python', python), ('go', go)]:
        docs = guide_files(repo)
        reference[lang] = {}
        for name in {method.split('.')[0] for method in methods}:
            reference[lang].update(sections(resource_page(docs, name).read_text(), methods))
    errors = []
    preview = (python / 'specs/preview-control-extensions.json').is_file()
    models = model_fields(python)
    required = {} if preview else target_required(python)
    for method, (arguments, result_type) in sorted(declared(python).items()):
        py_expected = arguments - TRANSPORT
        if preview:
            py_expected -= CURRENT_UNAVAILABLE.get(method, set())
        go_expected = py_expected - BINDING
        if py_expected & BINDING:
            go_expected.add('connection')
        # Plugin selection is local to the Python handle, outside the POP request.
        if method in {'sandbox.create', 'sandbox.connect'}:
            py_expected.add('data_plane')
        paths = {}
        response_conditions = {}
        conditions = {}
        for language, expected in [('python', py_expected), ('go', go_expected)]:
            block = reference[language].get(method, '')
            conditions[language] = {normalize(v): condition for v, condition in table_rows(block, '入参')
                                    if re.fullmatch(r'\w+', v)}
            documented = set(conditions[language])
            expected = {normalize(v) for v in expected}
            missing = expected - documented
            extra = documented - expected - {normalize(v) for v in TRANSPORT}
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
        if not preview:
            for language, blocks in reference.items():
                rows = {response_path(row, method, language): condition
                        for row, condition in table_rows(blocks[method], '出参字段')}
                for path in sorted(required[method]):
                    if '必返' not in rows.get(path, ''):
                        errors.append(f'{language} {method} response {path} must be documented as required by OpenAPI')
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
    print('All control parameter and response-field tables match the public models and paired guide.')
