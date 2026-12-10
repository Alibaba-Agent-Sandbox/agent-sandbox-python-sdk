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
from agent_sandbox_sdk._schema_data import OPERATIONS


ROOT = Path(__file__).resolve().parents[1]
SPEC_PATH = Path(os.environ.get("SDK_TEST_OPENAPI", ROOT / "specs/control-2026-12-15.json"))
SPEC = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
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
            if (method != "parameters" and op.get("x-sandbox-sdk-expose", True)
                    and "CustomDomain" not in op["tags"]):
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


def test_native_pop_operations_have_no_sdk_route_resource_or_public_model():
    hidden = {op["operationId"] for item in SPEC["paths"].values() for op in item.values()
              if isinstance(op, dict) and op.get("x-sandbox-sdk-expose") is False}
    domain_actions = {op["operationId"] for item in SPEC["paths"].values() for op in item.values()
                      if isinstance(op, dict) and op.get("tags") == ["CustomDomain"]}
    assert domain_actions == {"CreateCustomDomain", "ListCustomDomains", "GetCustomDomain",
                              "UpdateCustomDomain", "DeleteCustomDomain"}
    assert set(OPERATIONS).isdisjoint(hidden | domain_actions)
    assert set(public_calls()) == set(OPERATIONS) == {op["operationId"] for _, _, op, _ in controls()}

    client = AgentSandbox(endpoint="https://sandbox.example.test")
    annotations = get_type_hints(AgentSandbox)
    stub = files("agent_sandbox_sdk").joinpath("client.pyi").read_text(encoding="utf-8")
    typed_resources = set(re.findall(r"^    (\w+): type\[", stub, re.MULTILINE))
    assert typed_resources == {name for name, value in vars(client).items() if isinstance(value, type)}
    for name in ("CustomDomain", "Metric", "Metrics", "ResourceUsage", "ResourceGroup", "ResourceTag"):
        for prefix in ("", "Async"):
            assert not hasattr(client, prefix + name)
            assert prefix + name not in annotations
    assert not any(name.startswith("CustomDomain") for name in dir(models))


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
def test_accepted_and_failed_requests_expose_declared_headers_without_replay(use_async):
    operations = {op["operationId"]: op for _, _, op, _ in controls()}
    for op in operations.values():
        if op["tags"] == ["Sandbox"]:
            assert "Retry-After" in op["responses"]["429"]["headers"]
        if op["tags"] in (["Sandbox"], ["WarmPool"]):
            assert "Retry-After" in op["responses"]["503"]["headers"]
    accepted = operations["DeleteWarmPool"]["responses"]["202"]["headers"]
    assert {name: field["schema"] for name, field in accepted.items()} == {
        "Retry-After": {"type": "string"}, "Location": {"type": "string"},
    }

    location = "/pop/2026-12-15/teams/t/warmPools/template"
    replies = {
        "DeleteWarmPool": (202, {"Retry-After": "2", "Location": location}, "200"),
        "GetSandbox": (429, {"Retry-After": "7"}, "Throttling"),
        "DescribeWarmPool": (503, {"Retry-After": "9"}, "ServiceUnavailable"),
    }
    received = []

    class Handler(BaseHTTPRequestHandler):
        def respond(self):
            action = self.headers["x-acs-action"]
            received.append(action)
            status, headers, code = replies[action]
            data = json.dumps({"code": code, "message": "test", "requestId": "test"}).encode()
            self.send_response(status)
            for name, value in headers.items():
                self.send_header(name, value)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        do_DELETE = do_GET = respond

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
                def call(resource, method, **args):
                    bound = getattr(client, ("Async" if use_async else "") + resource)
                    return getattr(bound, method)(team_id="t", **args)

                result = call("WarmPool", "delete", template_id="template")
                if use_async:
                    result = await result
                assert result.api_metadata.headers["retry-after"] == "2"
                assert result.api_metadata.headers["location"] == location
                for resource, args, status, wait in (
                    ("Sandbox", {"sandbox_id": "s"}, 429, "7"),
                    ("WarmPool", {"template_id": "template"}, 503, "9"),
                ):
                    with pytest.raises(CloudApiError) as error:
                        result = call(resource, "get_info", **args)
                        if use_async:
                            await result
                    assert error.value.status_code == status
                    assert error.value.headers["retry-after"] == wait

            asyncio.run(exercise())
        finally:
            server.shutdown()
            worker.join()
    assert received == ["DeleteWarmPool", "GetSandbox", "DescribeWarmPool"]
