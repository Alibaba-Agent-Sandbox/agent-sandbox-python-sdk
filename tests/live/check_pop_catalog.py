"""Compare a downloaded Alibaba Cloud Sandbox 2026-08-20 API catalog with this preview wheel."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

from agent_sandbox_sdk import AgentSandbox
from agent_sandbox_sdk._native_schema import NATIVE_INPUT_OVERRIDES, OPERATIONS, SCHEMAS


# The service catalog includes operations outside the preview SDK.
NATIVE_ONLY = {
    "ChangeResourceGroup", "GetMetricData", "GetResourceUsage", "CreateCustomDomain",
    "GetCustomDomain", "ListCustomDomains", "UpdateCustomDomain", "DeleteCustomDomain",
}
ROUTES = Path(__file__).resolve().parents[1] / "fixtures" / "control_routes.tsv"


# These input-only nulls are allowed by the service descriptions; the native base
# schema does not mark them. Keep all other fields tied to the independent catalog.
NULLABLE_INPUT = {
    "CreateTemplate": {"runtimeConfig.vpcBindings"},
    "UpdateTemplate": {"runtimeConfig.vpcBindings"},
    "CreateApiKey": {"vpcBindings"},
    "UpdateApiKey": {"ipWhitelist", "ipBlacklist", "vpcBindings"},
    "UpdateQuota": {"scalingCpuCoresPerMinute", "createSnapshotConcurrency", "pauseConcurrency",
                    "createSandboxWithSnapshotConcurrency", "resumeConcurrency"},
}


def shape_fields(path, node, definitions, required=False):
    if "$ref" in node:
        node = {**definitions[node["$ref"].rsplit("/", 1)[1]], **node}
    nullable = node.get("nullable", False)
    if "anyOf" in node:
        branches = [branch for branch in node["anyOf"] if branch.get("type") != "null"]
        if len(branches) != 1:
            raise ValueError(f"unreviewed input union at {path}")
        nullable = len(branches) < len(node["anyOf"])
        node = branches[0]
    yield path, (node.get("type"), node.get("format"), required or node.get("required") is True,
                 nullable, tuple(node.get("enum", ())))
    required_fields = node.get("required", ())
    for key, child in node.get("properties", {}).items():
        yield from shape_fields(path + "." + key, child, definitions,
                                isinstance(required_fields, list) and key in required_fields)
    if "items" in node:
        yield from shape_fields(path + "[]", node["items"], definitions)
    if isinstance(node.get("additionalProperties"), dict):
        yield from shape_fields(path + "[*]", node["additionalProperties"], definitions)


def compare_inputs(document):
    expected_defs = document["components"]["schemas"]
    installed_defs = {**SCHEMAS, **NATIVE_INPUT_OVERRIDES}
    errors = []
    checked = 0
    for action in sorted(OPERATIONS.keys() & document["apis"].keys()):
        service = document["apis"][action]
        sdk = OPERATIONS[action]
        if sdk["path"] != service["path"] or sdk["method"].lower() not in [m.lower() for m in service["methods"]]:
            errors.append(f"{action} HTTP method or path")
        expected, mapped = {}, {}
        for p in service["parameters"]:
            loc, wire = p["in"], p["name"]
            if loc == "body":
                expected.update(shape_fields("body", p["schema"], expected_defs))
            else:
                # Snapshot Team is mandatory in the field description.
                required = (loc == "path" or p.get("required", False) or
                            (wire == "teamID" and action in ("GetSnapshot", "DeleteSnapshot")
                             and "必填" in p["schema"].get("description", "")))
                expected.update(shape_fields(loc + "." + wire, p["schema"], expected_defs, required))
        for loc, wire, shape, required in sdk["parameters"].values():
            mapped.update(shape_fields(loc + "." + wire, shape, SCHEMAS, required))
        by_position = {k: v for k, v in expected.items() if k != "body"}
        for path in sorted(mapped.keys() | by_position.keys()):
            if mapped.get(path) != by_position.get(path):
                errors.append(f"{action} location or type: {path}")
        if sdk["body"]:
            actual = dict(shape_fields("body", sdk["body"], installed_defs))
            expected_body = {k: v for k, v in expected.items() if k == "body" or k.startswith("body.")}
            for key in NULLABLE_INPUT.get(action, ()):
                path = "body." + key
                if path in expected_body:
                    kind, fmt, req, _, enum = expected_body[path]
                    expected_body[path] = (kind, fmt, req, True, enum)
            for path in sorted(expected_body.keys() | actual.keys()):
                if expected_body.get(path) != actual.get(path):
                    errors.append(f"{action} request body: {path}")
        elif "body" in expected:
            errors.append(f"{action} missing request body")
        checked += len(by_position)
    return checked, errors


def main(catalog: Path) -> int:
    raw = catalog.read_bytes()
    document = json.loads(raw)
    native = set(document["apis"])
    outside_scope = {
        action for action, operation in document["apis"].items()
        if {"template-caches", "warmPools"}.intersection(operation["path"].split("/"))
    }
    scoped = native - outside_scope
    checked, input_differences = compare_inputs(document)
    with ROUTES.open(encoding="utf-8") as stream:
        bindings = {row["action"]: row["resource_method"] for row in csv.DictReader(stream, delimiter="\t")
                    if row["service"] == "native"}
    client = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com")
    missing_bindings = []
    for action, path in bindings.items():
        resource, method = path.split(".")
        if any(not callable(getattr(getattr(client, prefix + resource, None), method, None))
               for prefix in ("", "Async")):
            missing_bindings.append(action)
    report = {
        "catalog_sha256": hashlib.sha256(raw).hexdigest(),
        "catalog_operations": len(native),
        "in_scope_catalog_operations": len(scoped),
        "input_field_paths": checked,
        "input_differences": input_differences,
        "sdk_operations": len(bindings),
        "native_only": sorted(NATIVE_ONLY),
        "excluded_but_exposed": sorted(bindings.keys() & (NATIVE_ONLY | outside_scope)),
        "unaccounted_operations": sorted(scoped - bindings.keys() - NATIVE_ONLY),
        "removed_from_catalog": sorted((bindings.keys() | NATIVE_ONLY) - native),
        "runtime_mapping_differences": sorted(set(OPERATIONS) ^ bindings.keys()),
        "missing_public_methods": sorted(missing_bindings),
    }
    print(json.dumps(report, indent=2))
    return int(any(report[k] for k in ("excluded_but_exposed", "unaccounted_operations", "removed_from_catalog",
                                        "runtime_mapping_differences", "missing_public_methods", "input_differences")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path, help="api-docs.json from the Sandbox 2026-08-20 OpenAPI catalog")
    raise SystemExit(main(parser.parse_args().catalog))
