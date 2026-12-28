"""Compare shared preview controls with a pinned Go SDK's original checker."""

import argparse
import ast
from copy import deepcopy
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


HEADER = ("header", "Idempotency-Key", {"type": "string"}, False)
TEMPLATE_RUNTIME_INPUTS = (
    "CreateTemplateRuntimeConfig",
    "PublicUpdateTemplateRuntimeConfig",
)
HOOK_REF = {"$ref": "#/components/schemas/TemplateLifecycleHookConfig"}


def shared_contract(source):
    definitions = {
        statement.targets[0].id: ast.literal_eval(statement.value)
        for statement in ast.parse(source).body
        if isinstance(statement, ast.Assign)
    }
    parameters = definitions["OPERATIONS"]["CreateSandbox"]["parameters"]
    if parameters.pop("idempotency_key", None) != HEADER:
        raise ValueError("Sandbox.create must declare the optional Idempotency-Key header")
    for field, wire_name in (("metadata", "metadata"), ("env_vars", "envVars"), ("network", "network")):
        location, wire, shape, required = parameters[field]
        variants = shape.get("anyOf", [])
        if (
            (location, wire, required) != ("body", wire_name, False)
            or len(variants) != 2
            or variants[1] != {"type": "null"}
        ):
            raise ValueError(f"Sandbox.create {field} must accept an optional value or null")
        parameters[field] = (location, wire, variants[0], required)
    schemas = definitions["SCHEMAS"]["Target"]
    inputs = definitions.setdefault("TARGET_INPUT_OVERRIDES", {})
    for name in TEMPLATE_RUNTIME_INPUTS:
        runtime = deepcopy(inputs.get(name, schemas[name]))
        objects = [shape for shape in runtime.get("anyOf", [runtime]) if shape.get("type") == "object"]
        if len(objects) != 1:
            raise ValueError(f"{name} must declare one runtime config object")
        shape = objects[0]
        hook = shape["properties"].pop("lifecycleHookConfig", None)
        if hook != HOOK_REF or "lifecycleHookConfig" in shape.get("required", []):
            raise ValueError(f"{name} must declare the optional lifecycleHookConfig request")
        inputs[name] = runtime
    return "\n".join(f"{name} = {value!r}" for name, value in definitions.items())


def shared_resources(source):
    tree = ast.parse(source)
    for name in ("Sandbox", "AsyncSandbox"):
        resource = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == name)
        create = next(node for node in resource.body
                      if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "create")
        args = create.args
        index = next((index for index, arg in enumerate(args.kwonlyargs) if arg.arg == "idempotency_key"), None)
        if index is None or args.kw_defaults[index] is None:
            raise ValueError(f"{name}.create must declare a keyword-only, optional idempotency_key")
        args.kwonlyargs.pop(index)
        args.kw_defaults.pop(index)
    return ast.unparse(tree)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("python", type=Path)
    parser.add_argument("go", type=Path)
    args = parser.parse_args()
    # Run the pinned Go SDK checker on the shared contract without changing
    # the current Python source files.
    with TemporaryDirectory(prefix="sdk-shared-contract-") as directory:
        checkout = Path(directory)
        package = Path("src/agent_sandbox_sdk")
        original = args.python / package
        shared = checkout / package
        shared.mkdir(parents=True)
        (shared / "_schema_data.py").write_text(shared_contract((original / "_schema_data.py").read_text()))
        (shared / "_resources.py").write_text(shared_resources((original / "_resources.py").read_text()))
        shutil.copyfile(original / "_team_key_resources.py", shared / "_team_key_resources.py")
        subprocess.run(
            [sys.executable, "-I", args.go.resolve() / "scripts/check_python_parity.py", checkout], check=True
        )


if __name__ == "__main__":
    main()
