"""Independently compare public Python signatures against the supplied release protocol."""

import csv
import inspect
import json
import os
from importlib.resources import files
from pathlib import Path
import re
from typing import get_type_hints

import pytest

from agent_sandbox_sdk import AgentSandbox, UNSET
from agent_sandbox_sdk import models
from agent_sandbox_sdk._native_schema import OPERATIONS as NATIVE_OPERATIONS
from agent_sandbox_sdk._schema_data import OPERATIONS


ROOT = Path(__file__).resolve().parents[1]
SPEC_PATH = Path(os.environ.get("SDK_TEST_OPENAPI", ROOT / "specs/control-2026-12-15.json"))
REGIONAL = json.loads((ROOT / "specs/regional-operations-2026-08-20.json").read_bytes())
REGIONAL_ACTIONS = {op["operationId"] for methods in REGIONAL["paths"].values() for op in methods.values()}
SPEC = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
GATEWAY = json.loads((ROOT / "specs/team-gateway-extensions.json").read_bytes())
COMPONENTS = {**SPEC["components"], "schemas": {**GATEWAY["schemas"], **SPEC["components"]["schemas"], **REGIONAL["schemas"]}}
OMITTED_RESOURCES = {"TemplateCache", "WarmPool", "Team", "ApiKey", "Quota", "ResourceTag", "ResourceGroup", "Metric", "Metrics"}
PREVIEW_EXCLUDED_RESOURCES = {"CustomDomain"} | OMITTED_RESOURCES


def resolve(node):
    if "$ref" in node:
        _, _, group, name = node["$ref"].split("/")
        return resolve(COMPONENTS[group][name])
    return node


def public_calls():
    # Locate the bound operation from the independent HTTP fixture, never from the
    # generated signature. Missing or accidentally swapped operations must fail.
    with (ROOT / "tests/fixtures/control_routes.tsv").open() as routes:
        return {row["public_action"]: row["resource_method"] for row in csv.DictReader(routes, delimiter="\t")}


def controls():
    for path, item in REGIONAL["paths"].items():
        for method, operation in item.items():
            yield path, method, operation, []
    for path, item in {**SPEC["paths"], **GATEWAY["paths"]}.items():
        for method, op in item.items():
            if (method != "parameters" and op.get("x-sandbox-sdk-expose", True)
                    and PREVIEW_EXCLUDED_RESOURCES.isdisjoint(op["tags"])):
                yield path, method, op, item.get("parameters", [])


def python_name(wire):
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2",
                  re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", wire)).lower()


@pytest.mark.parametrize(("path", "verb", "operation", "shared"), list(controls()),
                         ids=[op["operationId"] for _, _, op, _ in controls()])
def test_public_signature_wire_bindings_and_requiredness(path, verb, operation, shared):
    action = operation["operationId"]
    resource, method = public_calls()[action].split(".")
    client = AgentSandbox(endpoint="https://sandbox.example.test")
    expected = {}
    for field in map(resolve, [*shared, *operation.get("parameters", [])]):
        expected[python_name(field["name"])] = (field["in"], field["name"], field.get("required", False))
    for field in operation.get("x-sdk-context", []):
        expected[python_name(field["name"])] = ("context", field["name"], field.get("required", False))
    if action == "ListTemplates":
        # The preview also exposes the current native ListTemplates prefix query.
        expected["prefix"] = ("query", "prefix", False)
    body = operation.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema", {})
    root = resolve(body)
    branches = [root] if root.get("properties") else [resolve(b) for b in root.get("oneOf", [])]
    for branch in branches:
        for wire in branch.get("properties", {}):
            always_required = all(wire in b.get("required", []) for b in branches)
            expected[python_name(wire)] = ("body", wire, always_required)
    if action == "ListSandboxes":
        expected["metadata"] = ("query", "metadata", False)
        expected["order"] = ("query", "order", False)
        expected["started_after"] = ("query", "startedAfter", False)
    if action == "CreateSandbox":
        expected["secure"] = ("body", "secure", False)
        expected["mcp"] = ("body", "mcp", False)
        expected["auto_pause_memory"] = ("body", "autoPauseMemory", False)
    if action == "CreateTemplate":
        expected["build_config"] = ("body", "buildConfig", False)
        expected.pop("qos")
    if action in {"CreateTemplate", "ListVolumes", "ListSnapshots"}:
        expected["team_id"] = ("path", "teamId", False)
    # These fields exist only in the supplied future contract. Preview has a
    # separate append operation and no PUT of the full list of existing mounts.
    for field in {
        "CreateSandbox": ("client_token", "idle_timeout", "paused_retention", "resource_tags"),
        "UpdateSandbox": ("idle_timeout", "volume_mounts"),
        "CreateTemplate": ("client_token",),
        "CreateSnapshot": ("client_token", "snapshot_retention"),
    }.get(action, ()):
        assert expected.pop(field)[0] == "body"
    transport = OPERATIONS[action]
    assert (transport["path"], transport["method"]) == (path, verb.upper())
    assert {name: (loc, wire, required) for name, (loc, wire, _, required) in
            transport["parameters"].items()} == expected
    assert set(transport["responses"]) == {int(status) for status in operation["responses"] if status.startswith("2")}
    for prefix in ("", "Async"):
        call = getattr(getattr(client, prefix + resource), method)
        parameters = dict(inspect.signature(call).parameters)
        assert parameters.pop("request_timeout").default is None
        assert parameters.pop("api_headers").default is None
        if action == "CreateSandbox":
            assert parameters.pop("cpu").default is UNSET
            assert parameters.pop("memory_size").default is UNSET
        if action == "ListSandboxes":
            assert parameters.pop("template_name").default is UNSET
        if action in ("CreateSandbox", "ConnectSandbox"):
            assert parameters.pop("data_plane").default is UNSET
            for option in ("proxy", "logger", "envd_version", "envd_url", "envd_direct_url"):
                assert parameters.pop(option).default is None
        if action == "ConnectSandbox":
            assert parameters.pop("retries").default is None
        assert set(parameters) == set(expected)
        assert get_type_hints(call)["return"]
        for name, (_, _, required) in expected.items():
            assert parameters[name].default is (inspect.Parameter.empty if required else UNSET)


def test_release_projection_omits_out_of_scope_resource_definitions():
    contract = json.loads((ROOT / "specs/control-2026-12-15.json").read_bytes())
    for path in contract["paths"].values():
        for verb, operation in path.items():
            if verb != "parameters":
                assert OMITTED_RESOURCES.isdisjoint(operation["tags"])
    assert not any(resource in name for name in contract["components"]["schemas"] for resource in OMITTED_RESOURCES)
    assert "Tag" in contract["components"]["schemas"]


def test_regional_operations_use_their_own_contract_and_bindings():
    hidden = {op["operationId"] for item in SPEC["paths"].values() for op in item.values()
              if isinstance(op, dict) and op.get("x-sandbox-sdk-expose") is False}
    excluded_actions = {op["operationId"] for item in SPEC["paths"].values() for op in item.values()
                        if isinstance(op, dict) and PREVIEW_EXCLUDED_RESOURCES.intersection(op["tags"])}
    assert excluded_actions.issuperset({
        "CreateCustomDomain", "ListCustomDomains", "GetCustomDomain", "UpdateCustomDomain", "DeleteCustomDomain",
    })
    internal_reads = {"ListTeams", "GetTeam", "ListApiKeys", "DescribeApiKey"}
    assert set(NATIVE_OPERATIONS).difference(OPERATIONS) == internal_reads
    assert all(NATIVE_OPERATIONS[action]["method"] == "GET" for action in internal_reads)
    assert set(NATIVE_OPERATIONS).isdisjoint(excluded_actions - internal_reads)
    assert (set(OPERATIONS) - REGIONAL_ACTIONS).isdisjoint(hidden | excluded_actions)
    regional_template_routes = {"TemplateExists", "TemplateAliasExists", "GetTemplateTags", "GetTemplateBuildStatus",
                                "AssignTemplateTags", "RemoveTemplateTags"}
    assert set(public_calls()) == set(OPERATIONS) | regional_template_routes
    assert set(OPERATIONS) == {op["operationId"] for _, _, op, _ in controls()} | {"AppendSandboxMounts"}

    client = AgentSandbox(endpoint="https://sandbox.example.test")
    annotations = get_type_hints(AgentSandbox)
    stub = files("agent_sandbox_sdk").joinpath("client.pyi").read_text(encoding="utf-8")
    typed_resources = set(re.findall(r"^    (\w+): type\[", stub, re.MULTILINE))
    assert typed_resources == {name for name, value in vars(client).items() if isinstance(value, type)}
    scoped = client.with_options(request_timeout=5)
    for name in OMITTED_RESOURCES | {"APIKey"}:
        for prefix in ("", "Async"):
            assert not hasattr(client, prefix + name)
            assert not hasattr(scoped, prefix + name)
            assert prefix + name not in annotations
    assert not any(name.startswith(tuple(OMITTED_RESOURCES - {"ResourceTag"})) for name in dir(models))
    assert models.ResourceTagOptions and models.ResourceTagInfo
    assert callable(client.Sandbox.get_metrics) and callable(client.AsyncSandbox.get_metrics)


def test_oauth_provider_inputs_match_the_gateway():
    assert not {"user_assertion_ref", "user_federation"} & models.OAuthConfig.__annotations__.keys()
    assert set(models.OAuthProviderOptions.__annotations__) == {"provider", "scopes", "custom_parameters"}
    assert not hasattr(models, "OAuthFederationProviderOptions")
