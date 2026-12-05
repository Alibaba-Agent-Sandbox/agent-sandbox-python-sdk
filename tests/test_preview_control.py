"""Drive the public preview control methods over a scripted current-service transport."""
import asyncio
from types import SimpleNamespace
from unittest.mock import Mock

import httpx
import pytest

from agent_sandbox_sdk import (
    AgentSandbox, CloudApiError, CloudResponseContractError, CurrentSandboxConnection,
    CurrentSandboxInfo, CurrentSandboxPage, DataConnectionUnavailable, PreviewUnsupportedError,
    UNSET, models,
)
from agent_sandbox_sdk import _preview_control


TEAM = "example-team"
DOMAIN = "cn-hangzhou.e2b.fc.aliyuncs.com"
CURRENT = "https://api." + DOMAIN
CONNECTED = {"sandboxID": "owned", "domain": DOMAIN, "envdVersion": "0.5.2",
             "envdAccessToken": "instance-token", "trafficAccessToken": "traffic-token"}


@pytest.fixture
def wire(monkeypatch):
    outgoing = []
    replies = []
    def route(request):
        outgoing.append(request)
        status, value, headers = replies.pop(0)
        return httpx.Response(status, json=value, headers=headers) if value is not None else httpx.Response(status, headers=headers)
    transport = httpx.MockTransport(route)
    sync, asynchronous = httpx.Client, httpx.AsyncClient
    monkeypatch.setattr(_preview_control, "httpx", SimpleNamespace(
        Request=httpx.Request, Client=lambda **kw: sync(transport=transport, **kw),
        AsyncClient=lambda **kw: asynchronous(transport=transport, **kw)))
    yield SimpleNamespace(sent=outgoing, add=lambda status, value=None, **headers: replies.append((status, value, headers)))
    assert not replies


def client(**changes):
    args = dict(endpoint="sandbox.cn-hangzhou.aliyuncs.com", api_key="manual-key", api_key_team_id=TEAM,
                credential=Mock(get_credential=Mock(side_effect=AssertionError("unexpected POP lookup")),
                                get_credential_async=Mock(side_effect=AssertionError("unexpected POP lookup"))))
    return AgentSandbox(**{**args, **changes})


def args_sent(req, *, method, path, json_value=None, query=None):
    import json
    assert req.url.host == "api." + DOMAIN and req.url.path == path and req.method == method
    assert req.headers["x-api-key"] == "manual-key" and req.headers.get("authorization") is None
    assert not any(h in req.headers for h in ("x-access-token", "x-acs-action", "e2b-traffic-access-token"))
    assert dict(req.url.params) == (query or {})
    if json_value is None:
        assert not req.content
    else:
        assert json.loads(req.content) == json_value


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_current_sandbox_lifecycle_uses_only_team_key_and_actual_responses(wire, asynchronous):
    async def workflow():
        cloud = client()
        resource = cloud.AsyncSandbox if asynchronous else cloud.Sandbox
        async def result(call):
            return await call if asynchronous else call
        wire.add(201, CONNECTED)
        sb = await result(resource.create("base", team_id=TEAM, timeout=120, metadata={"tag": "sample"},
                         env_vars={"CASE": "value"}, network={"allow_public_traffic": False, "allow_internet_access": False}))
        args_sent(wire.sent[-1], method="POST", path="/sandboxes", json_value={
            "templateID": "base", "timeout": 120, "metadata": {"tag": "sample"}, "envVars": {"CASE": "value"},
            "secure": True, "network": {"allowPublicTraffic": False}, "allow_internet_access": False})
        assert isinstance(sb.result, CurrentSandboxConnection) and sb.team_id == TEAM
        assert not hasattr(sb.result, "team_id") and sb.result.sandbox_id == "owned"
        assert sb.envd_api_url == "https://49983-owned." + DOMAIN and sb.files is not None
        wire.add(200, {"sandboxID": "owned", "state": "snapshot_failed", "metadata": {"tag": "sample"},
                       "clientID": "original", "newField": 7, "templateID": "base"})
        info = await result(sb.get_info(api_headers={"x-request-id": "trace"}))
        args_sent(wire.sent[-1], method="GET", path="/sandboxes/owned")
        assert wire.sent[-1].headers["x-request-id"] == "trace"
        assert isinstance(info, CurrentSandboxInfo) and info.state == "snapshot_failed" and info.envd_version is UNSET
        assert (info.extra_fields, info.template_id) == ({"clientID":"original", "newField":7}, "base")
        wire.add(204)
        updated = await result(sb.update(timeout=250))
        args_sent(wire.sent[-1], method="POST", path="/sandboxes/owned/timeout", json_value={"timeout": 250})
        assert isinstance(updated, models.EmptyOperationResult) and updated.api_metadata.status_code == 204
        wire.add(204)
        rules = {"example.org": [{"transform": {"headers": {"X-Example": "abc"}}}]}
        await result(sb.update(network={"allow_internet_access": False, "allow_out": ["example.org"], "rules": rules}))
        args_sent(wire.sent[-1], method="PUT", path="/sandboxes/owned/network",
                  json_value={"allow_internet_access": False, "allowOut": ["example.org"], "rules": rules})
        wire.add(204)
        paused = await result(sb.pause(memory=True))
        args_sent(wire.sent[-1], method="POST", path="/sandboxes/owned/pause", json_value={"memory": True})
        assert isinstance(paused, models.EmptyOperationResult)
        wire.add(201, {**CONNECTED, "envdAccessToken": "refreshed"})
        assert await result(sb.connect()) is sb and sb.result.envd_access_token == "refreshed"
        args_sent(wire.sent[-1], method="POST", path="/sandboxes/owned/connect", json_value={"timeout":300})
        wire.add(204)
        assert isinstance(await result(sb.kill()), models.EmptyOperationResult)
        args_sent(wire.sent[-1], method="DELETE", path="/sandboxes/owned")
        wire.add(404, {"code": "SandboxExpired", "message": "ended"})
        with pytest.raises(CloudApiError) as exc:
            await result(sb.get_info())
        assert (exc.value.status_code, exc.value.code) == (404, "SandboxExpired")
        page = resource.list(team_id=TEAM, state=["snapshotting", "terminated"], max_results=8)
        assert len(wire.sent) == 8
        wire.add(200, [{"sandboxID": "owned", "state": "terminated"}], **{"x-next-token": "cursor+/="})
        items = await result(page.next_items())
        args_sent(wire.sent[-1], method="GET", path="/v2/sandboxes",
                  query={"state":"snapshotting,terminated", "limit":"8"})
        assert isinstance(page.last_result, CurrentSandboxPage) and items[0].state == "terminated"
        wire.add(200, [])
        assert await result(page.next_items()) == [] and not page.has_next
        assert wire.sent[-1].url.params["nextToken"] == "cursor+/=" and len(wire.sent) == 10
    asyncio.run(workflow())


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_preview_invalid_or_unsupported_inputs_cannot_resolve_a_key_or_send(wire, asynchronous):
    cloud = client(api_key=None, api_key_team_id=None)
    resource = cloud.AsyncSandbox if asynchronous else cloud.Sandbox
    for name, positional, kwargs in (
        ("create", ("base",), {"metadata": {"fc.sandbox.id": "other"}}),
        ("create", (), {"template_name": "base"}), ("create", ("base",), {"auto_resume": False}),
        ("create", ("base",), {"network": {"rules": {"example.org": [{"transform": {"tls_skip_verify": True}}]}}}), ("update", ("owned",), {"idle_timeout": None}),
        ("update", ("owned",), {"timeout": 200, "network": {"deny_out": []}}),
        ("list", (), {"template_id": "absent"}), ("pause", ("owned",), {"memory": False}),
        ("connect", ("owned",), {"memory": False}), ("list", (), {"state": ["resuming"]}), ("list", (), {"resource_tags":[{"key":"env","value":"qa"}]}),
        ("allocate_l4_endpoint", ("owned",), {"internal_port": 8080}),
    ):
        with pytest.raises((PreviewUnsupportedError, ValueError)):
            value = getattr(resource, name)(*positional, team_id=TEAM, **kwargs)
            if name == "list":
                value = value.next_items()
            if asynchronous:
                asyncio.run(value)
    other = client()
    with pytest.raises(ValueError, match="team_id"):
        other.Sandbox.kill("owned", team_id="another-team")
    assert not wire.sent


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_current_credential_failure_and_redirect_are_not_replayed(wire, asynchronous):
    c = client()
    resource = c.AsyncSandbox if asynchronous else c.Sandbox
    for status in (401, 403, 307, 429, 503):
        wire.add(status, {"code":str(status)}, location="https://other.example.invalid")
        with pytest.raises(CloudApiError) as err:
            value = resource.create("base", team_id=TEAM, request_timeout=1)
            if asynchronous:
                asyncio.run(value)
        assert err.value.status_code == status
    assert [r.url.host for r in wire.sent] == ["api." + DOMAIN]*5


def test_current_connection_never_infers_data_origin_from_another_host(wire):
    c = client()
    wire.add(201, {**CONNECTED, "domain": "other.example.test"})
    handle = c.Sandbox.create("base", team_id=TEAM)
    with pytest.raises(DataConnectionUnavailable):
        handle.is_running()
    assert len(wire.sent) == 1 and handle.team_id == TEAM
    wire.add(200, {**CONNECTED, "sandboxID": "different"})
    with pytest.raises(CloudResponseContractError, match="sandboxID"):
        handle.connect()
    wire.add(201, {"sandboxID":"created-id"})
    with pytest.raises(CloudResponseContractError) as exc:
        c.Sandbox.create("base", team_id=TEAM)
    assert exc.value.sandbox_id == "created-id"
    assert handle.result.sandbox_id == "owned"


def test_direct_key_configuration_requires_its_team_and_single_destination(wire):
    for settings in ({"api_key_team_id": None}, {"api_key": None}, {"api_key": "bad\nkey"},
                     {"sandbox_endpoint": "https://api.cn-beijing.sandbox.aliyuncs.com"},
                     {"create_api_key_if_missing": True}, {"endpoint": "https://custom.example.test"}):
        with pytest.raises(ValueError):
            client(**settings)
    with pytest.raises(ValueError):
        client().Sandbox.get_info("owned", team_id=TEAM, api_headers={"Authorization": "forged"})
    assert not wire.sent


def test_preview_runtime_types_follow_the_current_response():
    from typing import get_args, get_type_hints
    c = client()
    for resource in (c.Sandbox, c.AsyncSandbox):
        assert get_type_hints(resource.get_info)["return"] is CurrentSandboxInfo
        assert get_type_hints(resource.update)["return"] is models.EmptyOperationResult
        assert get_type_hints(resource.pause)["return"] is models.EmptyOperationResult
        assert get_args(get_type_hints(resource.list)["return"]) == (CurrentSandboxInfo, CurrentSandboxPage)


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_current_details_and_list_items_preserve_wire_fields(wire, asynchronous):
    async def workflow():
        cloud = client()
        resource = cloud.AsyncSandbox if asynchronous else cloud.Sandbox
        headers = {"X-Custom-Header": "sample-header-value"}
        extra = {
            "clientID": "client-id", "alias": "demo", "cpuCount": 2, "memoryMB": 2048,
            "diskSizeMB": 10240, "domain": DOMAIN, "envdAccessToken": "sample-envd-value",
            "allowInternetAccess": False,
            "network": {
                "allowPublicTraffic": False, "httpsPorts": [443], "maskRequestHost": "example.org",
                "allowOut": ["one.example"], "denyOut": ["192.0.2.1"],
                "egressProxy": {"address": "proxy.example:1080", "username": "reader"},
                "rules": {"API.Example": [{"transform": {"headers": headers}}]},
                "unrecognizedKey": "extension",
            },
            "lifecycle": {"autoResume": False, "onTimeout": "future-policy"},
            "volumeMounts": [{"name": "reports", "path": "/work", "futureFlag": True}],
        }
        row = {"sandboxID": "owned", "state": "running", "templateID": "returned", **extra}
        wire.add(200, row)
        call = resource.get_info("owned", team_id=TEAM)
        info = await call if asynchronous else call
        assert info.template_id == "returned"
        assert (info.client_id, info.alias, info.cpu_count) == ("client-id", "demo", 2)
        assert (info.memory_mb, info.disk_size_mb) == (2048, 10240)
        assert info.domain == DOMAIN and info.envd_access_token == "sample-envd-value"
        assert info.allow_internet_access is False
        assert info.network.allow_public_traffic is False and info.network.https_ports == [443]
        assert info.network.mask_request_host == "example.org"
        assert (info.network.allow_out, info.network.deny_out) == (["one.example"], ["192.0.2.1"])
        assert info.network.egress_proxy == {"address": "proxy.example:1080", "username": "reader"}
        assert info.network.rules["API.Example"][0]["transform"]["headers"] == headers
        assert info.network.extra_fields == {"unrecognizedKey": "extension"}
        assert info.lifecycle.auto_resume is False and info.lifecycle.on_timeout == "future-policy"
        assert (info.volume_mounts[0].name, info.volume_mounts[0].path) == ("reports", "/work")
        assert info.extra_fields == extra
        assert "sample-envd-value" not in repr(info)
        assert "sample-header-value" not in repr(info.network)

        page = resource.list(team_id=TEAM)
        wire.add(200, [
            {"sandboxID": "listed", "state": "terminated", "cpuCount": 0, "volumeMounts": []},
            {"sandboxID": "partial", "state": "paused", "domain": None,
             "allowInternetAccess": None, "network": None, "volumeMounts": None,
             "lifecycle": {"futureField": 1}},
        ])
        items = await page.next_items() if asynchronous else page.next_items()
        listed, partial = items
        assert listed.cpu_count == 0 and listed.volume_mounts == []
        assert listed.client_id is listed.alias is listed.network is listed.lifecycle is UNSET
        assert partial.domain is partial.allow_internet_access is partial.network is partial.volume_mounts is None
        assert partial.lifecycle.on_timeout is partial.lifecycle.auto_resume is UNSET
        assert partial.lifecycle.extra_fields == {"futureField": 1}

    asyncio.run(workflow())


@pytest.mark.parametrize("wire_name,field,value,error_path", [
    ("memoryMB", "memory_mb", "sensitive-value", "$.memoryMB"),
    ("cpuCount", "cpu_count", True, "$.cpuCount"),
    ("diskSizeMB", "disk_size_mb", 1.0, "$.diskSizeMB"),
    ("allowInternetAccess", "allow_internet_access", 1, "$.allowInternetAccess"),
    ("network", "network", "sensitive-value", "$.network"),
    ("network", "network", {"httpsPorts": [True]}, "$.network.httpsPorts[0]"),
    ("network", "network", {"allowOut": [False]}, "$.network.allowOut[0]"),
    ("network", "network", {"egressProxy": {"username": "sensitive-value"}}, "$.network.egressProxy.address"),
    ("network", "network", {"rules": {"private-host": [{"transform": {"headers": {"private-header": 0}}}]}},
     "$.network.rules.*[0].transform.headers.*"),
    ("lifecycle", "lifecycle", {"autoResume": "sensitive-value"}, "$.lifecycle.autoResume"),
    ("volumeMounts", "volume_mounts", ["sensitive-value"], "$.volumeMounts[0]"),
    ("volumeMounts", "volume_mounts", [{"path": []}], "$.volumeMounts[0].path"),
])
def test_invalid_optional_view_only_fails_when_read(wire, wire_name, field, value, error_path):
    resource = client().Sandbox
    row = {"sandboxID": "owned", "state": "running", "templateID": "base",
           "alias": "readable", wire_name: value}
    wire.add(200, row)
    info = resource.get_info("owned", team_id=TEAM)
    wire.add(200, [row, {"sandboxID": "second", "state": "paused"}])
    first, second = resource.list(team_id=TEAM).next_items()
    assert second.sandbox_id == "second"
    for item in (info, first):
        assert item.template_id == "base" and item.alias == "readable"
        assert item.extra_fields[wire_name] == value
        with pytest.raises(CloudResponseContractError) as failure:
            getattr(item, field)
        assert failure.value.field_path == error_path
        assert all(secret not in str(failure.value) for secret in ("sensitive-value", "private-host", "private-header"))


def test_network_proxy_projects_only_returned_address_and_username(wire):
    proxy = {"address": "proxy.example:1080", "password": "private-password", "futureSecret": "private-extension"}
    proxies = [proxy, {**proxy, "username": "reader"}]
    wire.add(200, [{"sandboxID": "owned", "state": "running", "network": {"egressProxy": item}}
                   for item in proxies])
    items = client().Sandbox.list(team_id=TEAM).next_items()
    assert [item.network.egress_proxy for item in items] == [
        {"address": "proxy.example:1080"},
        {"address": "proxy.example:1080", "username": "reader"},
    ]
    assert [item.extra_fields["network"]["egressProxy"] for item in items] == proxies
