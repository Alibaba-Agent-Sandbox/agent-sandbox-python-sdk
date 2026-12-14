"""Independently compare public Python signatures against the supplied release protocol."""

import asyncio
import csv
import inspect
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from pathlib import Path
import re
from threading import Thread
from typing import get_type_hints

import pytest
from alibabacloud_credentials.client import Client as CredentialClient
from alibabacloud_credentials.models import Config

from agent_sandbox_sdk import AgentSandbox, CloudApiError, CloudResponseContractError, UNSET
from agent_sandbox_sdk import models
from agent_sandbox_sdk._control import _result
from agent_sandbox_sdk._schema_data import OPERATIONS, SCHEMAS


ROOT = Path(__file__).resolve().parents[1]
SPEC_PATH = Path(os.environ.get("SDK_TEST_OPENAPI", ROOT / "specs/control-2026-12-15.json"))
REGIONAL = json.loads((ROOT / "specs/regional-operations-2026-08-20.json").read_bytes())
REGIONAL_ACTIONS = {op["operationId"] for methods in REGIONAL["paths"].values() for op in methods.values()}
SPEC = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
COMPONENTS = {**SPEC["components"], "schemas": {**SPEC["components"]["schemas"], **REGIONAL["schemas"]}}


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
    for path, item in REGIONAL["paths"].items():
        for method, operation in item.items():
            yield path, method, operation, []
    for path, item in SPEC["paths"].items():
        for method, op in item.items():
            if (method != "parameters" and op.get("x-sandbox-sdk-expose", True)
                    and op["tags"][0] not in {"CustomDomain", "TemplateCache", "WarmPool"}):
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
    if action in ("GetMetricData", "GetResourceUsage"):
        expected["qos"] = expected["sandbox_plan"]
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
        if action in ("CreateSandbox", "ConnectSandbox"):
            for option in ("proxy", "logger", "envd_version", "envd_url", "envd_direct_url"):
                assert parameters.pop(option).default is None
        if action == "ConnectSandbox":
            assert parameters.pop("retries").default is None
        if action == "ListSandboxes":
            assert parameters.pop("template_name").default is UNSET
        if action == "ListTemplates":
            assert parameters.pop("prefix").default is UNSET
        assert set(parameters) == set(expected)
        assert get_type_hints(call)["return"]
        for name, (_, _, required) in expected.items():
            assert parameters[name].default is (inspect.Parameter.empty if required else UNSET)


def test_regional_operations_use_their_own_contract_and_bindings():
    hidden = {op["operationId"] for item in SPEC["paths"].values() for op in item.values()
              if isinstance(op, dict) and op.get("x-sandbox-sdk-expose") is False}
    domain_actions = {op["operationId"] for item in SPEC["paths"].values() for op in item.values()
                      if isinstance(op, dict) and op.get("tags") == ["CustomDomain"]}
    assert domain_actions == {"CreateCustomDomain", "ListCustomDomains", "GetCustomDomain",
                              "UpdateCustomDomain", "DeleteCustomDomain"}
    assert (set(OPERATIONS) - REGIONAL_ACTIONS).isdisjoint(hidden | domain_actions)
    assert set(public_calls()) == set(OPERATIONS) == {op["operationId"] for _, _, op, _ in controls()}

    client = AgentSandbox(endpoint="https://sandbox.example.test")
    annotations = get_type_hints(AgentSandbox)
    stub = files("agent_sandbox_sdk").joinpath("client.pyi").read_text(encoding="utf-8")
    typed_resources = set(re.findall(r"^    (\w+): type\[", stub, re.MULTILINE))
    assert typed_resources == {name for name, value in vars(client).items() if isinstance(value, type)}
    for name in ("Metric", "ResourceTag", "TemplateCache", "WarmPool"):
        for prefix in ("", "Async"):
            assert not hasattr(client, prefix + name)
            assert prefix + name not in annotations
    assert not any(name.startswith(("WarmPool", "TemplateCache")) for name in dir(models))
    assert not any("WarmPool" in name or "TemplateCache" in name for name in SCHEMAS["Target"])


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
    with pytest.raises(CloudResponseContractError) as error:
        _result("GetVolume", (200, {}, body))
    assert "private" not in str(error.value)


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_sandbox_errors_expose_declared_headers_without_replay(use_async):
    operations = {op["operationId"]: op for _, _, op, _ in controls()}
    for op in operations.values():
        if op["tags"] == ["Sandbox"]:
            assert "Retry-After" in op["responses"]["429"]["headers"]
            assert "Retry-After" in op["responses"]["503"]["headers"]
    replies = iter([(429, "7", "Throttling"), (503, "9", "ServiceUnavailable")])
    received = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            action = self.headers["x-acs-action"]
            received.append(action)
            status, wait, code = next(replies)
            data = json.dumps({"code": code, "message": "test", "requestId": "test"}).encode()
            self.send_response(status)
            self.send_header("Retry-After", wait)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        worker = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        worker.start()
        try:
            client = AgentSandbox(
                endpoint=f"http://127.0.0.1:{server.server_port}",
                credential=CredentialClient(Config(type="access_key", access_key_id="test", access_key_secret="test")),
            )

            async def exercise():
                resource = client.AsyncSandbox if use_async else client.Sandbox
                for status, wait in ((429, "7"), (503, "9")):
                    with pytest.raises(CloudApiError) as error:
                        result = resource.get_info("s", team_id="t")
                        if use_async:
                            await result
                    assert error.value.status_code == status
                    assert error.value.headers["retry-after"] == wait

            asyncio.run(exercise())
        finally:
            server.shutdown()
            worker.join()
    assert received == ["GetSandbox", "GetSandbox"]
