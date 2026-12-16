"""Compare a downloaded Alibaba Cloud Sandbox 2026-08-20 API catalog with this preview wheel."""

import argparse
import csv
import hashlib
import inspect
import json
from pathlib import Path

from agent_sandbox_sdk import AgentSandbox
from agent_sandbox_sdk import _native_schema, _schema_data


# Account administration is outside the SDK. These four POP reads stay private.
PRIVATE_READS = {"ListTeams", "GetTeam", "ListApiKeys", "DescribeApiKey"}
EXCLUDED_OPERATIONS = PRIVATE_READS | {
    "CreateTeam", "UpdateTeam", "DeleteTeam", "CreateApiKey", "UpdateApiKey", "ResetApiKey", "DeleteApiKey",
    "ListQuota", "DescribeQuota", "UpdateQuota", "DeleteQuota", "ChangeResourceGroup", "GetMetricData",
}
# These public methods dispatch directly to the regional POP transport.
REGIONAL_OPERATIONS = {
    "GetResourceUsage", "CreateCustomDomain",
    "GetCustomDomain", "ListCustomDomains", "UpdateCustomDomain", "DeleteCustomDomain",
}
# The deployed numeric paginator and these response fields are verified additions
# to the catalog. Their declared types and positions must also match the wheel.
INTEGER = ("integer", None, False, False, ())
BOOLEAN = ("boolean", None, False, False, ())
DOMAIN_PAGINATION = {"pageNumber": INTEGER, "pageSize": INTEGER}
REGIONAL_RECEIPTS = {"ListCustomDomains", "GetResourceUsage"}
ROUTES = Path(__file__).resolve().parents[1] / "fixtures" / "control_routes.tsv"


# These input-only nulls are allowed by the service descriptions; the native base
# schema does not mark them. Keep all other fields tied to the independent catalog.
NULLABLE_INPUT = {
    "CreateTemplate": {"runtimeConfig.vpcBindings"},
    "UpdateTemplate": {"runtimeConfig.vpcBindings"},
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


def compare_inputs(document, operations, definitions, installed_defs, *, regional=False):
    expected_defs = document["components"]["schemas"]
    errors = []
    checked = 0
    for action in sorted(operations.keys() & document["apis"].keys()):
        service = document["apis"][action]
        sdk = operations[action]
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
        if regional:
            if sdk.get("api_version") != document["info"]["version"]:
                errors.append(f"{action} signed POP version")
            json_query = {p["name"]: "json" for p in service["parameters"]
                          if p["in"] == "query" and p.get("style") == "json"}
            if sdk.get("query_encoding", {}) != json_query:
                errors.append(f"{action} query encoding")
            if action == "ListCustomDomains":
                for wire, shape in DOMAIN_PAGINATION.items():
                    expected.setdefault("query." + wire, shape)
        for loc, wire, shape, required in sdk["parameters"].values():
            mapped.update(shape_fields(loc + "." + wire, shape, definitions, required))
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


def compare_regional_responses(document, operations, definitions):
    errors, checked = [], 0
    for action in sorted(operations.keys() & document["apis"].keys()):
        service = document["apis"][action]["responses"]
        expected_statuses = {int(code) for code in service if code.startswith("2")}
        responses = operations[action]["responses"]
        if set(responses) != expected_statuses:
            errors.append(f"{action} success statuses")
        for status in sorted(responses.keys() & expected_statuses):
            expected = dict(shape_fields("response", service[str(status)]["schema"], document["components"]["schemas"]))
            if action == "ListCustomDomains":
                for wire, shape in DOMAIN_PAGINATION.items():
                    expected.setdefault("response." + wire, shape)
            if action in REGIONAL_RECEIPTS:
                expected.setdefault("response.success", BOOLEAN)
                expected.setdefault("response.httpStatusCode", INTEGER)
            actual = dict(shape_fields("response", responses[status][1], definitions))
            errors.extend(f"{action} HTTP {status} {path}" for path in sorted(actual.keys() | expected.keys())
                          if actual.get(path) != expected.get(path))
            checked += len(expected)
    return checked, errors


def main(catalog: Path) -> int:
    raw = catalog.read_bytes()
    document = json.loads(raw)
    native = set(document["apis"])
    outside_scope = EXCLUDED_OPERATIONS | {
        action for action, operation in document["apis"].items()
        if {"template-caches", "warmPools"}.intersection(operation["path"].split("/"))
    }
    scoped = native - outside_scope
    # Mirror the installed transport's dispatch: regional methods use the
    # public operation table, existing preview adapters use the native table.
    native_ops = _native_schema.OPERATIONS
    regional = {action: op for action, op in _schema_data.OPERATIONS.items() if op.get("api_version")}
    target_defs = _schema_data.SCHEMAS["Target"]
    checked, input_differences = compare_inputs(document, native_ops, _native_schema.SCHEMAS,
                                                {**_native_schema.SCHEMAS, **_native_schema.NATIVE_INPUT_OVERRIDES})
    additional, differences = compare_inputs(document, regional, target_defs,
                                            {**target_defs, **_schema_data.TARGET_INPUT_OVERRIDES}, regional=True)
    response_paths, response_differences = compare_regional_responses(
        document, regional, {**target_defs, **_schema_data.TARGET_OUTPUT_OVERRIDES}
    )
    input_differences.extend(differences)
    with ROUTES.open(encoding="utf-8") as stream:
        bindings = {row["action"]: row["resource_method"] for row in csv.DictReader(stream, delimiter="\t")
                    if row["service"] == "native"}
    client = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com")
    missing_bindings, signature_differences = [], []
    for action, path in bindings.items():
        resource, method = path.split(".")
        for prefix in ("", "Async"):
            name = prefix + resource + "." + method
            bound = getattr(getattr(client, prefix + resource, None), method, None)
            if not callable(bound):
                missing_bindings.append(name)
            elif action in regional:
                params = inspect.signature(bound).parameters
                business = {k: v for k, v in params.items() if k not in {"api_headers", "request_timeout"}}
                expected = regional[action]["parameters"]
                if set(business) != set(expected) or any(
                    (parameter.default is inspect.Parameter.empty) != expected[key][3]
                    for key, parameter in business.items() if key in expected
                ):
                    signature_differences.append(name)
    report = {
        "catalog_sha256": hashlib.sha256(raw).hexdigest(),
        "catalog_operations": len(native),
        "in_scope_catalog_operations": len(scoped),
        "input_field_paths": checked + additional,
        "regional_input_field_paths": additional,
        "regional_response_field_paths": response_paths,
        "regional_response_differences": response_differences,
        "regional_public_signature_differences": signature_differences,
        "input_differences": input_differences,
        "sdk_operations": len(bindings),
        "private_reads": sorted(PRIVATE_READS & native_ops.keys()),
        "regional_operations": sorted(regional),
        "excluded_but_exposed": sorted(bindings.keys() & outside_scope),
        "unaccounted_operations": sorted(scoped - bindings.keys()),
        "removed_from_catalog": sorted((bindings.keys() | PRIVATE_READS) - native),
        "regional_mapping_differences": sorted(regional.keys() ^ REGIONAL_OPERATIONS),
        "runtime_mapping_differences": sorted((native_ops.keys() | regional.keys()) ^ (bindings.keys() | PRIVATE_READS)),
        "missing_public_methods": sorted(missing_bindings),
    }
    print(json.dumps(report, indent=2))
    return int(any(report[k] for k in ("excluded_but_exposed", "unaccounted_operations", "removed_from_catalog",
                                        "runtime_mapping_differences", "missing_public_methods", "input_differences",
                                        "regional_mapping_differences", "regional_public_signature_differences",
                                        "regional_response_differences")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path, help="api-docs.json from the Sandbox 2026-08-20 OpenAPI catalog")
    raise SystemExit(main(parser.parse_args().catalog))
