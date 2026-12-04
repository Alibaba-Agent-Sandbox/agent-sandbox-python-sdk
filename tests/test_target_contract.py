"""Independently compare public Python signatures against the supplied release protocol."""

import csv
import inspect
import json
from pathlib import Path
import re
from typing import get_type_hints

import pytest

from agent_sandbox_sdk import AgentSandbox, CloudResponseContractError, UNSET
from agent_sandbox_sdk import models
from agent_sandbox_sdk._control import _result
from agent_sandbox_sdk._schema_data import OPERATIONS


ROOT = Path(__file__).resolve().parents[1]
SPEC = json.loads((ROOT / "specs/control-2026-12-15.json").read_text())
COMPONENTS = SPEC["components"]


def resolve(node):
    if "$ref" in node:
        _, _, group, name = node["$ref"].split("/")
        return resolve(COMPONENTS[group][name])
    return node


def public_calls():
    # Locate the bound operation from the independent HTTP fixture, never from the
    # generated signature. Missing or accidentally swapped operations must fail.
    with (ROOT / "tests/fixtures/control_routes.tsv").open() as routes:
        return {row["action"]: row["resource_method"] for row in csv.DictReader(routes, delimiter="\t")}


def controls():
    for path, item in SPEC["paths"].items():
        for method, op in item.items():
            if method != "parameters" and op.get("x-sandbox-sdk-expose", True):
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
    body = operation.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema", {})
    root = resolve(body)
    branches = [root] if root.get("properties") else [resolve(b) for b in root.get("oneOf", [])]
    for branch in branches:
        for wire in branch.get("properties", {}):
            always_required = all(wire in b.get("required", []) for b in branches)
            expected[python_name(wire)] = ("body", wire, always_required)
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
        if action == "UpdateApiKey":
            assert parameters.pop("empty_body").default is False
        assert set(parameters) == set(expected)
        assert get_type_hints(call)["return"]
        for name, (_, _, required) in expected.items():
            assert parameters[name].default is (inspect.Parameter.empty if required else UNSET)


def test_hidden_operations_have_no_public_route_or_resource():
    hidden = {op["operationId"] for item in SPEC["paths"].values() for op in item.values()
              if isinstance(op, dict) and op.get("x-sandbox-sdk-expose") is False}
    client = AgentSandbox(endpoint="https://sandbox.example.test")
    assert set(OPERATIONS).isdisjoint(hidden)
    assert set(public_calls()) == set(OPERATIONS)
    for name in ("Metrics", "ResourceUsage", "ResourceGroup", "ResourceTag"):
        for prefix in ("", "Async"):
            assert not hasattr(client, prefix + name)


def test_write_only_certificate_field_is_never_exposed_from_a_service_response():
    body = {"code": "200", "message": "OK", "requestId": "request",
            "customDomain": {"domain": "example.test", "certConfig": {"certificate": "public"}}}
    result = _result("GetCustomDomain", (200, {}, body))
    assert result.custom_domain.cert_config.certificate == "public"
    assert "private_key" not in get_type_hints(models.CustomDomainCertConfigInfo)
    body["customDomain"]["certConfig"]["privateKey"] = "must-remain-private"
    with pytest.raises(CloudResponseContractError) as error:
        _result("GetCustomDomain", (200, {}, body))
    assert "must-remain-private" not in str(error.value)


def test_nested_presence_and_read_side_state_use_target_models():
    minimal = {"sandboxId": "s", "teamId": "t", "state": "new-service-state", "onTimeout": "pause",
               "autoResume": False}
    base = {"requestId": "req", "code": "200", "message": "OK"}
    result = _result("GetSandbox", (200, {}, {**base, "sandbox": minimal}))
    assert isinstance(result, models.SandboxInfo)
    assert (result.state, result.auto_resume, result.paused_retention) == ("new-service-state", False, UNSET)
    bad = {**minimal, "autoResume": None}
    with pytest.raises(CloudResponseContractError):
        _result("GetSandbox", (200, {}, {**base, "sandbox": bad}))


def test_juicefs_volume_token_is_required_only_when_writing():
    client = AgentSandbox(endpoint="https://sandbox.example.test")
    config = {"name": "volume", "baseUrl": "https://storage.example.test"}
    with pytest.raises(ValueError, match="CreateVolume"):
        client.Volume.create("volume", team_id="test",
                             juice_fs_volume_config={"name": "volume", "base_url": config["baseUrl"]})
    body = {"code": "200", "message": "OK", "requestId": "r",
            "volume": {"volumeId": "v", "juiceFsVolumeConfig": config}}
    volume = _result("GetVolume", (200, {}, body)).volume
    assert volume.juice_fs_volume_config.base_url == config["baseUrl"]
    assert not hasattr(volume.juice_fs_volume_config, "token")
    config["token"] = "private"
    with pytest.raises(CloudResponseContractError):
        _result("GetVolume", (200, {}, body))
