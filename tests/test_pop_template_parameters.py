"""Template build parameters on the synchronous and asynchronous POP entry points."""

import asyncio
import json
from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from agent_sandbox_sdk import AgentSandbox


@pytest.fixture(params=[False, True], ids=["sync", "async"])
def template_call(request, monkeypatch):
    client = AgentSandbox(endpoint="https://sandbox.example.test")
    responses = json.loads((Path(__file__).parent / "fixtures/control_results.json").read_text())
    bodies = []

    def record(action, **params):
        bodies.append(params["body"])
        name = "TemplateCreateResult" if action == "CreateTemplate" else "TemplateUpdateResult"
        return 200, {}, responses[name]["payload"]

    monkeypatch.setattr(client._transport, "request", record)
    monkeypatch.setattr(client._transport, "request_async", AsyncMock(side_effect=record))
    resource = client.AsyncTemplate if request.param else client.Template

    def call(method, config):
        params = {"team_id": "t", "build_config": config}
        if method == "create":
            result = resource.create(name="demo", **params)
        else:
            result = resource.update(template_id="tpl", **params)
        return asyncio.run(result) if request.param else result

    return call, bodies


@pytest.mark.parametrize("method", ["create", "update"])
def test_template_step_values_reach_transport(template_call, method):
    call, bodies = template_call
    invalid = [
        ("USER", ["app", "yes"]),
        ("USER", ["user:"]),
        ("USER", ["1000:staff"]),
        ("RUN", [""]),
        ("RUN", ["id", "app:staff"]),
        ("ENV", ["A", "1", "B"]),
        ("ENV", ["1KEY", "value"]),
        ("ENV", ["KEY", "line\n"]),
        ("ENV", ["KEY", "x\x00y"]),
        ("WORKDIR", ["a", "b"]),
    ]
    for kind, args in invalid:
        config = {"image": "registry.example/base", "steps": [{"type": kind, "args": args}]}
        call(method, config)
        assert bodies[-1]["buildConfig"] == config


@pytest.mark.parametrize("method", ["create", "update"])
def test_template_step_values_and_utf8_command_boundary(template_call, method):
    call, bodies = template_call
    limit = "界" * 5461 + "a"
    assert len(limit.encode("utf-8")) == 16 * 1024
    for field in ("start_command", "ready_command"):
        call(method, {"image": "registry.example/base", field: limit + "b"})
        wire = {"start_command": "startCommand", "ready_command": "readyCommand"}[field]
        assert bodies[-1]["buildConfig"][wire] == limit + "b"
    steps = [
        {"type": "USER", "args": ["app:staff", "false"]},
        {"type": "USER", "args": ["1000:1000", "true"]},
        {"type": "WORKDIR", "args": ["relative/path"]},
        {"type": "ENV", "args": ["_KEY", "", "OTHER_2", "value with spaces"]},
        {"type": "RUN", "args": ["printf test", ""]},
    ]
    call(method, {"image": "registry.example/base", "start_command": limit, "ready_command": limit, "steps": steps})
    assert len(bodies) == 3
    assert bodies[-1]["buildConfig"] == {
        "image": "registry.example/base", "startCommand": limit, "readyCommand": limit, "steps": steps,
    }


def test_template_build_os_and_update_omission(template_call):
    call, bodies = template_call
    other_os = {"image": "registry.example/base", "os_type": "linux-arm64"}
    call("create", {**other_os, "install_storage_clients": True})
    steps = [{"type": "RUN", "args": ["id"]}]
    call("create", {**other_os, "steps": steps})
    call("create", {**other_os, "steps": [], "install_storage_clients": False})
    call("update", {"install_storage_clients": True, "steps": steps})
    call("update", {"start_command": None, "ready_command": None, "steps": None})
    call("update", None)
    assert [body["buildConfig"] for body in bodies] == [
        {"image": "registry.example/base", "osType": "linux-arm64", "installStorageClients": True},
        {"image": "registry.example/base", "osType": "linux-arm64", "steps": steps},
        {"image": "registry.example/base", "osType": "linux-arm64", "steps": [], "installStorageClients": False},
        {"installStorageClients": True, "steps": steps},
        {"startCommand": None, "readyCommand": None, "steps": None},
        None,
    ]


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_template_prefix_keeps_cursor_and_reads_extended_build_receipt(use_async, monkeypatch):
    api = AgentSandbox(endpoint="https://sandbox.example.test")
    calls = []
    sample = json.loads((Path(__file__).parent / "fixtures/control_results.json").read_bytes())["ListTemplates"]["payload"]
    base = sample["templates"][0]

    def receive(action, *, query, **_):
        assert action == "ListTemplates"
        calls.append(dict(query))
        if "nextToken" not in query:
            return 200, {}, {**sample, "nextToken": "second", "templates": [{**base, "name": "app"}]}
        row = {**base, "name": "App", "runtimeConfig": {"sandboxConfig": {"generation": 1}},
               "buildConfig": {"copy": {"enabled": False, "registryType": "acr", "image": "image"},
                               "envdInject": {"enabled": True}, "acrInstanceId": "source"}}
        return 200, {}, {**sample, "templates":[row]}

    monkeypatch.setattr(api._transport, "request", receive)
    monkeypatch.setattr(api._transport, "request_async", AsyncMock(side_effect=receive))
    pages = (api.AsyncTemplate if use_async else api.Template).list(team_id="t", prefix="App", max_results=1)
    def read(pager):
        return asyncio.run(pager.next_items()) if use_async else pager.next_items()
    assert read(pages) == [] and pages.has_next
    item, = read(pages)
    assert pages.last_result.templates == [item] and not pages.has_next
    assert item.build_config.copy.enabled is False and item.build_config.envd_inject.enabled is True
    assert item.runtime_config.sandbox_config.generation == 1 and item.build_config.acr_instance_id == "source"
    assert calls == [{"maxResults": 1}, {"maxResults": 1, "nextToken": "second"}]
    resource = api.AsyncTemplate if use_async else api.Template
    for opts in ({}, {"prefix": ""}):
        page = resource.list(team_id="t", max_results=1, **opts)
        first, = read(page)
        assert first.name == "app" and page.has_next
