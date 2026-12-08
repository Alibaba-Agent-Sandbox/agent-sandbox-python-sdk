"""Independently check the E2B-style proposal against fixed API sources.

Read-only by default; --output writes one new static verification JSON file.
No SDK imports, dependency installation or network/backend calls.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import inspect
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
TOPIC = ROOT / ".agents/research/2026-12-01-e2b-style-design"
NATIVE_PATH = ROOT / ".agents/research/2026-11-30-pop-e2b/sources/sandbox-api.json"
TARGET_PATH = ROOT / ".agents/research/2026-11-30-preview-api/sources/openapi.json"
E2B_SOURCE = NATIVE_PATH.parent / "e2b-guide/e2b"


def shape_fields(shape, schemas):
    """Walk allOf for root fields, independently of the document renderer."""
    result, required = {}, set()
    if "$ref" in shape:
        result, required = shape_fields(schemas[shape["$ref"].split("/")[-1]], schemas)
    for branch in shape.get("allOf", []):
        fields, needs = shape_fields(branch, schemas)
        result.update(fields)
        required.update(needs)
    result.update(shape.get("properties", {}))
    if isinstance(shape.get("required"), list):
        required.update(shape["required"])
    required.update(name for name, value in result.items() if value.get("required") is True)
    return result, required


def expected_fields(parameters, body, schemas):
    expected = {}
    for p in parameters:
        if p["in"] == "body":
            fields, required = shape_fields(p["schema"], schemas)
            expected.update({("body", "$." + name): name in required for name in fields})
        else:
            expected[(p["in"], p["name"])] = (
                p["in"] == "path" or p.get("required") is True or p.get("schema", {}).get("required") is True)
    if body:
        fields, required = shape_fields(body["content"]["application/json"]["schema"], schemas)
        expected.update({("body", "$." + name): name in required for name in fields})
    return expected


def signature_set(content):
    signatures = []
    for block in re.findall(r"```python\n(.*?)\n```", content, re.S):
        tree = ast.parse(block)
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                signatures.append((node.name, isinstance(node, ast.AsyncFunctionDef), ast.dump(node.args),
                                   ast.dump(node.returns) if node.returns else None))
    return signatures


def example_signature(method):
    """Build a bindable public call signature without importing the proposed SDK."""
    args = method.args
    params = []
    required_pos = len(args.args) - len(args.defaults)
    for i, arg in enumerate(args.args):
        if arg.arg != "cls":
            params.append(inspect.Parameter(arg.arg, inspect.Parameter.POSITIONAL_OR_KEYWORD,
                                            default=inspect.Parameter.empty if i < required_pos else None))
    for arg, default in zip(args.kwonlyargs, args.kw_defaults):
        params.append(inspect.Parameter(arg.arg, inspect.Parameter.KEYWORD_ONLY,
                                        default=inspect.Parameter.empty if default is None else None))
    return inspect.Signature(params)


def check_examples(doc, signatures):
    checked = 0
    for block in re.findall(r"```python\n(.*?)\n```", doc, re.S):
        for call in ast.walk(ast.parse(block)):
            if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Attribute):
                continue
            receiver = call.func.value
            if (not isinstance(receiver, ast.Attribute) or not isinstance(receiver.value, ast.Name)
                    or receiver.value.id != "client"):
                continue
            public = receiver.attr.removeprefix("Async") + "." + call.func.attr
            assert public in signatures, ("Unknown resource method in example", public)
            signatures[public].bind(*[None for _ in call.args], **{kw.arg: None for kw in call.keywords})
            checked += 1
    assert checked > 0, "No resource call examples checked"
    return checked


def check_recipes(doc, target):
    section = doc.split("### 3.2 ", 1)[1].split("### 3.3 ", 1)[0]
    owners = {"TemplateBase": {"from_image"},
              "TemplateBuilder": {"run_cmd", "set_workdir", "set_user", "set_envs", "set_start_cmd", "set_ready_cmd"}}
    upstream = ast.parse((E2B_SOURCE / "template/main.py").read_text())
    upstream_methods = {m.name: m for cls in upstream.body if isinstance(cls, ast.ClassDef) and cls.name in owners
                        for m in cls.body if isinstance(m, ast.FunctionDef) and m.name in owners[cls.name]}
    blocks = re.findall(r"```python\n(.*?)\n```", section, re.S)
    proposed = {m.name: m for block in blocks for cls in ast.parse(block).body if isinstance(cls, ast.ClassDef)
                for m in cls.body if isinstance(m, ast.FunctionDef)}
    assert set(upstream_methods) == set(proposed) == set.union(*owners.values())
    for name, method in proposed.items():
        assert ast.dump(method.args) == ast.dump(upstream_methods[name].args), ("Recipe signature drift", name)
        expected_return = {"set_start_cmd": "FinalTemplateRecipe", "set_ready_cmd": "FinalTemplateRecipe"}
        assert ast.unparse(method.returns) == expected_return.get(name, "TemplateRecipe"), name
    steps = target["components"]["schemas"]["TemplateBuildStep"]
    assert set(steps["properties"]["type"]["enum"]) == {"USER", "WORKDIR", "ENV", "RUN"}
    return len(proposed)


def check():
    native = json.loads(NATIVE_PATH.read_text())
    target = json.loads(TARGET_PATH.read_text())
    inv = json.loads((TOPIC / "inventory.json").read_text())
    author_draft = "Python-SDK统一E2B风格设计.md"
    author_sources = ROOT / ".agents" / "design"
    # Older research workspaces keep both author-maintained inputs in the original directory.
    if not (author_sources / author_draft).is_file() and (ROOT / "design" / author_draft).is_file():
        author_sources = ROOT / "design"
    doc = (author_sources / author_draft).read_text()
    expected = {}
    old = {"CreateTemplate", "GetTemplate", "ListTemplates", "UpdateTemplate", "DeleteTemplate"}
    for name, operation in native["apis"].items():
        if name not in old:
            expected[name] = (operation["path"], expected_fields(operation.get("parameters", []), None, native["components"]["schemas"]))
    for path, item in target["paths"].items():
        for operation in item.values():
            if not isinstance(operation, dict) or "operationId" not in operation:
                continue
            params = {}
            for p in item.get("parameters", []) + operation.get("parameters", []):
                if "$ref" in p:
                    p = target["components"]["parameters"][p["$ref"].split("/")[-1]]
                params[(p["in"], p["name"])] = p
            expected[operation["operationId"]] = (path, expected_fields(list(params.values()), operation.get("requestBody"), target["components"]["schemas"]))
    for operation in ("GetSnapshot", "DeleteSnapshot"):
        expected[operation][1][("query", "teamID")] = True

    # The authored document supersedes the older renderer with aliases.
    # Derive expected spelling from the original contracts, independently of its SDK generator.
    def public_field(wire):
        name = wire.removeprefix("$.")
        name = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
        return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name).lower()

    sections = re.split(r"^### C\d+ `", doc.split("## 5. ", 1)[0], flags=re.M)[1:]
    public_signatures = {}
    seen = set()
    for section in sections:
        public, action = re.match(r"([^`]+)` ← `([^`]+)`", section).groups()
        assert action not in seen, action
        seen.add(action)
        path, fields = expected[action]
        assert path in section, (action, path)
        aliases = {public_field(wire): needed for (_, wire), needed in fields.items()}
        public_names = set(aliases) | {"request_timeout", "api_headers"}
        if action == "UpdateApiKey":
            public_names.add("empty_body")
        block = re.search(r"```python\n(.*?)\n```", section, re.S).group(1)
        sync, asynchronous = ast.parse(block).body
        assert ast.dump(sync.args) == ast.dump(asynchronous.args), action
        assert isinstance(asynchronous, ast.FunctionDef if public.endswith(".list") else ast.AsyncFunctionDef), action
        sig = example_signature(sync)
        assert set(sig.parameters) == public_names, action
        for field, required in aliases.items():
            assert (sig.parameters[field].default is inspect.Parameter.empty) == required, (action, field)
        public_signatures[public] = sig
    assert seen == set(expected) and len(seen) == 53

    def data_sections(content):
        return dict(re.findall(r"^### ([DH]\d{2}) [^\n]+\n(.*?)(?=^### |^## |\Z)",
                               content, re.M | re.S))
    data = data_sections(doc)
    baseline = data_sections((author_sources / "Python-SDK融合规范.md").read_text())
    ids = {f"D{i:02}" for i in range(1, 26)} | {f"H{i:02}" for i in range(1, 11)}
    assert set(data) == ids
    for key in ids:
        assert signature_set(data[key]) == signature_set(baseline[key]), key
    assert "client.CodeInterpreterSandbox" not in doc
    routes = re.findall(r"^\| A(\d{2}) \| `([^`]+)`", doc, re.M)
    assert [int(n) for n, _ in routes] == list(range(1, 27))
    assert len({route for _, route in routes}) == 26
    assert check_recipes(doc, target) == 7
    checked_examples = check_examples(doc, public_signatures)
    for destination in re.findall(r"\[[^\]\n]+\]\(([^)\n]+)\)", doc):
        assert destination.startswith(("https://", "http://", "#")), destination
    for path, key in ((TARGET_PATH, "target"), (NATIVE_PATH, "native")):
        assert hashlib.sha256(path.read_bytes()).hexdigest() == inv["source_sha256"][key]
    return {"status": "PASS", "control_operations": len(seen),
            "root_control_fields": sum(len(fields) for _, fields in expected.values()),
            "e2b_native_main": 25, "native_handle_methods": 10, "envd_http_operations": len(routes),
            "examples_bound": checked_examples, "logical_methods": 99, "scope": "source contract"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Read-only, also the default")
    parser.add_argument("--output", type=Path, help="One new output file, relative to project root")
    args = parser.parse_args()
    report = check()
    if args.output:
        output = ROOT / args.output
        with output.open("x") as stream:
            json.dump(report, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
