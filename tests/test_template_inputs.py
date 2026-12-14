"""Verify the hosted template build inputs at the signed HTTP boundary."""
import asyncio
import itertools
import json

import httpx
import pytest
from alibabacloud_credentials.client import Client as Credentials
from alibabacloud_credentials.models import Config

from agent_sandbox_sdk import AgentSandbox, ApiClient, CloudApiError, ConnectionConfig


@pytest.fixture(params=("sync", "async"))
def template_wire(request):
    writes = []
    origin = "https://template.example.test"

    def handle(req):
        action = req.headers["x-acs-action"]
        assert req.headers["x-acs-version"] == "2026-08-20"
        assert req.headers["authorization"].startswith("ACS3-HMAC-SHA256")
        if action == "GetTemplate":
            return httpx.Response(200, json={"templateID": "tpl", "teamID": "t", "name": "build-test"})
        writes.append((action, json.loads(req.content)))
        return httpx.Response(400, json={"code": "BuildRejected", "message": "regional build error",
                                         "requestId": "write-request"})

    api = ApiClient(ConnectionConfig(api_url=origin), transport=httpx.MockTransport(handle))
    client = AgentSandbox(endpoint=origin, api_client=api, credential=Credentials(
        Config(type="access_key", access_key_id="fixture", access_key_secret="fixture")))
    resource = client.AsyncTemplate if request.param == "async" else client.Template

    def submit(method, **options):
        call = getattr(resource, method)("build-test" if method == "create" else "tpl", team_id="t", **options)
        return asyncio.run(call) if request.param == "async" else call

    def captured(method, **options):
        before = len(writes)
        with pytest.raises(CloudApiError) as caught:
            submit(method, **options)
        error = caught.value
        assert (error.status_code, error.code, error.message, error.request_id) == (
            400, "BuildRejected", "regional build error", "write-request")
        assert len(writes) == before + 1
        assert writes[-1][0] == ("CreateTemplate" if method == "create" else "UpdateTemplate")
        return writes[-1][1]

    return submit, captured, writes


@pytest.mark.parametrize("method,kind", (("create", "default"), ("create", "layer"), ("update", None)))
def test_raw_build_actions_preserve_omission_empty_and_each_boolean(template_wire, method, kind):
    _, captured, _ = template_wire
    options = {"template_type": kind} if kind else {}
    for cp, inject, install in itertools.product((None, False, True), repeat=3):
        config = {}
        expected = {}
        if cp is not None:
            config["copy"] = {"enabled": cp, "image": "destination:v2"}
            expected["copy"] = {"enabled": cp, "image": "destination:v2"}
        if inject is not None:
            config["envd_inject"] = {"enabled": inject}
            expected["envdInject"] = {"enabled": inject}
        if install is not None:
            config["install_storage_clients"] = install
            expected["installStorageClients"] = install
        body = captured(method, build_config=config, **options)
        assert body["buildConfig"] == expected
        assert ("runtimeConfig" in body) == (kind == "default")
    if method == "create":
        body = captured(method, **options)
        assert "buildConfig" not in body
        assert body.get("runtimeConfig") == ({"sandboxConfig": {"generation": 2}} if kind == "default" else None)
    body = captured(method, build_config={"copy": {}, "envd_inject": {}}, **options)
    assert body["buildConfig"] == {"copy": {}, "envdInject": {}}


@pytest.mark.parametrize("method,kind", (("create", "default"), ("create", "layer"), ("update", None)))
def test_raw_source_commands_and_steps_reach_the_regional_service(template_wire, method, kind):
    _, captured, _ = template_wire
    command = "界" * 5500
    steps = [{"type": "COPY", "args": ["src", "dest"]},
             {"type": "USER", "args": ["1000:staff", "custom"]},
             {"type": "ENV", "args": ["NAME", "one\ntwo", "last"]},
             {"type": "RUN", "args": ["", "app:staff"]},
             {"type": "WORKDIR", "args": []}, {"type": "RUN"}, {"args": []}, {}]
    build = {"image": "source:v1", "registry_type": "acree", "acr_instance_id": "source-acr",
             "os_type": "windows-osworld", "start_command": command, "ready_command": command,
             "steps": steps, "registry_config": {"auth_config": {"user_name": "source-reader"}},
             "vpc_config" if kind else "network_config": {"vpc_id": "source-vpc"}}
    options = {"template_type": kind} if kind else {}
    body = captured(method, build_config=build, **options)
    assert "buildConfig" not in body
    source = body["runtimeConfig"]["sandboxConfig"]
    assert source == {"image": "source:v1", "registryType": "acree", "acrInstanceId": "source-acr",
                      "osType": "windows-osworld", "startCommand": command, "readyCommand": command,
                      "steps": steps, "registryConfig": {"authConfig": {"userName": "source-reader"},
                                                        "networkConfig": {"vpcId": "source-vpc"}},
                      **({"generation": 2} if kind == "default" else {})}
    body = captured(method, build_config={**build, "install_storage_clients": True}, **options)
    assert body["buildConfig"] == {"installStorageClients": True}
    assert body["runtimeConfig"]["sandboxConfig"] == source


def test_service_decides_if_registry_needs_an_instance_id(template_wire):
    _, captured, _ = template_wire
    assert captured("update", qos="future")["plan"] == "future"
    body = captured("create", build_config={"registry_type": "acree"})
    assert body["runtimeConfig"]["sandboxConfig"] == {"registryType": "acree", "generation": 2}


def test_layer_source_runtime_fields_share_the_regional_shape(template_wire):
    _, captured, _ = template_wire
    for runtime, expected in (
        ({"sandbox_config": {"generation": 2}}, {"sandboxConfig": {"generation": 2, "image": "r/layer"}}),
        ({"allowed_vpcs": []}, {"vpcBindings": [], "sandboxConfig": {"image": "r/layer"}}),
    ):
        body = captured("create", template_type="layer", runtime_config=runtime, build_config={"image": "r/layer"})
        assert body["runtimeConfig"] == expected and "buildConfig" not in body


@pytest.mark.parametrize("method", ("create", "update"))
def test_explicit_empty_sandbox_config_is_preserved(template_wire, method):
    _, captured, _ = template_wire
    options = {"template_type": "layer"} if method == "create" else {}
    assert captured(method, runtime_config={}, **options)["runtimeConfig"] == {}
    body = captured(method, runtime_config={"sandbox_config": {}}, **options)
    assert body["runtimeConfig"] == {"sandboxConfig": {}}


@pytest.mark.parametrize("method", ("create", "update"))
def test_build_argument_types(template_wire, method):
    submit, _, writes = template_wire
    invalid = [{"steps": [{"type": "RUN", "args": [1]}]}, {"install_storage_clients": "yes"}]
    for config in invalid:
        with pytest.raises((TypeError, ValueError)):
            submit(method, build_config=config)
    assert not writes
