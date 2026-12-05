"""Template build parameters on the synchronous and asynchronous POP entry points."""

import inspect

import pytest

from agent_sandbox_sdk import AgentSandbox
from agent_sandbox_sdk._control import _prepare


@pytest.fixture(params=[False, True], ids=["sync", "async"])
def template_call(request):
    client = AgentSandbox(endpoint="https://sandbox.example.test")
    resource = client.AsyncTemplate if request.param else client.Template
    bodies = []

    def call(method, config):
        args = {"team_id": "t", "build_config": config}
        args.update({"name": "demo"} if method == "create" else {"template_id": "tpl"})
        bound = inspect.signature(getattr(resource, method)).bind(**args)
        bound.apply_defaults()
        prepared = _prepare("CreateTemplate" if method == "create" else "UpdateTemplate", bound.arguments)
        bodies.append(prepared["body"])

    return call, bodies


@pytest.mark.parametrize("method", ["create", "update"])
def test_template_step_values_before_transport(template_call, method):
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
        with pytest.raises(ValueError):
            call(method, {"image": "registry.example/base", "steps": [{"type": kind, "args": args}]})
    assert bodies == []


@pytest.mark.parametrize("method", ["create", "update"])
def test_template_step_values_and_utf8_command_boundary(template_call, method):
    call, bodies = template_call
    limit = "界" * 5461 + "a"
    assert len(limit.encode("utf-8")) == 16 * 1024
    for field in ("start_command", "ready_command"):
        with pytest.raises(ValueError, match="16 KiB"):
            call(method, {"image": "registry.example/base", field: limit + "b"})
    steps = [
        {"type": "USER", "args": ["app:staff", "false"]},
        {"type": "USER", "args": ["1000:1000", "true"]},
        {"type": "WORKDIR", "args": ["relative/path"]},
        {"type": "ENV", "args": ["_KEY", "", "OTHER_2", "value with spaces"]},
        {"type": "RUN", "args": ["printf test", ""]},
    ]
    call(method, {"image": "registry.example/base", "start_command": limit, "ready_command": limit, "steps": steps})
    assert len(bodies) == 1
    assert bodies[0]["buildConfig"] == {
        "image": "registry.example/base", "startCommand": limit, "readyCommand": limit, "steps": steps,
    }


def test_template_build_os_and_update_omission(template_call):
    call, bodies = template_call
    other_os = {"image": "registry.example/base", "os_type": "linux-arm64"}
    with pytest.raises(ValueError, match="linux-amd64"):
        call("create", {**other_os, "install_storage_clients": True})
    steps = [{"type": "RUN", "args": ["id"]}]
    with pytest.raises(ValueError, match="linux-amd64"):
        call("create", {**other_os, "steps": steps})
    call("create", {**other_os, "steps": [], "install_storage_clients": False})
    call("update", {"install_storage_clients": True, "steps": steps})
    call("update", {"start_command": None, "ready_command": None, "steps": None})
    call("update", None)
    assert [body["buildConfig"] for body in bodies] == [
        {"image": "registry.example/base", "osType": "linux-arm64", "steps": [], "installStorageClients": False},
        {"installStorageClients": True, "steps": steps},
        {"startCommand": None, "readyCommand": None, "steps": None},
        None,
    ]
