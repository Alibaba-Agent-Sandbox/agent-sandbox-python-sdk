"""Exercise target control handles and plugin lifecycles at the HTTP boundary."""

import asyncio
import inspect
import json
from types import SimpleNamespace

import httpx
import pytest

from agent_sandbox_sdk import (
    AgentSandbox, AsyncSandboxHandle, CloudApiError, CloudResponseContractError, DataConnectionUnavailable,
    DataPlanePlugin, SandboxHandle,
)


REGION_DOMAIN = "cn-hangzhou.e2b.fc.aliyuncs.com"
ENDPOINT = "sandbox.cn-hangzhou.aliyuncs.com"


class TestCredentials:
    def get_credential(self):
        return SimpleNamespace(access_key_id="test-id", access_key_secret="test-secret",
                               security_token="test-sts", provider_name="test")

    async def get_credential_async(self):
        return self.get_credential()


@pytest.fixture
def gateway(monkeypatch):
    state = SimpleNamespace(calls=[], sandbox_id="instance-1", team_id="team", domain=REGION_DOMAIN,
                            token="instance-token")

    def handle(request, mode):
        state.calls.append((request, mode))
        action = request.headers.get("X-Acs-Action")
        if action:
            if getattr(state, "reject", None) == action:
                return httpx.Response(403, json={"code": "Denied", "message": "fixture", "requestId": "reject"})
            envelope = {"code": "OK", "message": "", "requestId": "test"}
            if action in {"CreateSandbox", "ConnectSandbox"}:
                envelope["sandbox"] = {
                    "sandboxId": state.sandbox_id, "teamId": state.team_id, "state": "running",
                    "onTimeout": "kill", "autoResume": False, "accessToken": state.token,
                    "trafficAccessToken": getattr(state, "traffic", "traffic-only"), "domain": state.domain,
                }
                if hasattr(state, "envd_version"):
                    envelope["sandbox"]["envdVersion"] = state.envd_version
            return httpx.Response(200, json=envelope)
        if request.url.path.endswith("/metrics"):
            return httpx.Response(200, json=[])
        pytest.fail("unexpected data request")


    sync = httpx.MockTransport(lambda request: handle(request, "sync"))
    asynchronous = httpx.MockTransport(lambda request: handle(request, "async"))
    monkeypatch.setattr(httpx.Client, "_transport_for_url", lambda self, url: sync)
    monkeypatch.setattr(httpx.AsyncClient, "_transport_for_url", lambda self, url: asynchronous)
    return state


def resource(mode, endpoint=ENDPOINT):
    client = AgentSandbox(endpoint=endpoint, credential=TestCredentials(),
                          api_headers={"X-Cloud-Only": "control-value"})
    return client.AsyncSandbox if mode == "async" else client.Sandbox


async def call(method, *args, **kwargs):
    result = method(*args, **kwargs)
    return await result if inspect.isawaitable(result) else result


@pytest.mark.parametrize("mode", ["sync", "async"])
@pytest.mark.parametrize("use_both", [False, True])
def test_public_endpoint_alias_preserves_service_routes(gateway, mode, use_both):
    options = {"endpoint": ENDPOINT} if use_both else {}
    client = AgentSandbox(api_url=f"https://{ENDPOINT.upper()}:443/", credential=TestCredentials(), **options)
    if use_both:
        gateway.domain = "cn-hangzhou-vpc.sandbox.aliyuncs.com"
    sandboxes = client.AsyncSandbox if mode == "async" else client.Sandbox

    async def run():
        sb = await call(sandboxes.connect, gateway.sandbox_id, team_id="team")
        assert sb.get_host(443) == f"443-instance-1.{gateway.domain}"
        assert await call(sandboxes.get_metrics, gateway.sandbox_id, api_key="team-key") == []

    asyncio.run(run())
    control, metrics = (request for request, _ in gateway.calls)
    assert control.url.host == ENDPOINT and "Authorization" in control.headers
    assert metrics.url.host == "api.cn-hangzhou.e2b.fc.aliyuncs.com"
    assert metrics.headers["X-API-Key"] == "team-key" and "Authorization" not in metrics.headers


@pytest.mark.parametrize("other", [
    "sandbox-vpc.cn-hangzhou.aliyuncs.com", "sandbox.cn-beijing.aliyuncs.com", ENDPOINT + ":8443",
])
def test_conflicting_pop_aliases_are_rejected(other):
    with pytest.raises(ValueError, match="endpoint and api_url"):
        AgentSandbox(endpoint=ENDPOINT, api_url=other, credential=TestCredentials())


def test_private_pop_origin_does_not_select_a_public_route(gateway, monkeypatch):
    monkeypatch.delenv("E2B_API_URL", raising=False)
    monkeypatch.delenv("E2B_DOMAIN", raising=False)
    endpoint = "sandbox-vpc.cn-hangzhou.aliyuncs.com"
    client = AgentSandbox(api_url=endpoint, credential=TestCredentials())
    sb = client.Sandbox.connect(gateway.sandbox_id, team_id="team")
    with pytest.raises(DataConnectionUnavailable):
        sb.get_host(8080)
    with pytest.raises(ValueError, match="regional Team-key API URL"):
        client.Sandbox.get_metrics(gateway.sandbox_id, api_key="team-key")
    (control, _), = gateway.calls
    assert control.url.host == endpoint and "Authorization" in control.headers


@pytest.mark.parametrize("mode", ["sync", "async"])
@pytest.mark.parametrize("endpoint,domain,instance_id,token", [
    ("sandbox.cn-hangzhou.example.org", REGION_DOMAIN, "instance", "token"),
    (ENDPOINT + ":9443", REGION_DOMAIN, "instance", "token"),
    (ENDPOINT, "cn-beijing.e2b.fc.aliyuncs.com", "instance", "token"),
    (ENDPOINT.upper() + ":443", "cn-beijing-vpc.sandbox.aliyuncs.com", "instance", "token"),
    (ENDPOINT, REGION_DOMAIN + ".example.org", "instance", "token"),
    (ENDPOINT, REGION_DOMAIN, "sibling.other", "token"),
    (ENDPOINT, REGION_DOMAIN, "a" * 58, "token"),
    (ENDPOINT, REGION_DOMAIN, "-start", "token"),
    (ENDPOINT, REGION_DOMAIN, "instance", ""),
    (ENDPOINT, REGION_DOMAIN, "instance", "a\nb"),
])
def test_unknown_route_or_invalid_token_never_triggers_probe(gateway, mode, endpoint, domain, instance_id, token):
    gateway.domain, gateway.sandbox_id, gateway.token = domain, instance_id, token

    async def run():
        plugin = _reports_plugin(lambda ctx: ctx, access="instance")
        sb = await call(resource(mode, endpoint).create, team_id="team", template_id="tpl", data_plane=plugin)
        assert sb.data.access_token is None
        assert sb.data.traffic_access_token is None
        assert sb.sandbox_id == instance_id
        await call(sb.kill)
    asyncio.run(run())
    assert [req.headers["X-Acs-Action"] for req, _ in gateway.calls] == ["CreateSandbox", "DeleteSandbox"]


@pytest.mark.parametrize("mode", ["sync", "async"])
@pytest.mark.parametrize("expected_team,expected_sandbox_id", [("other-team", "instance-1"), ("team", "other-id")])
def test_identity_mismatch_fails_before_health(gateway, mode, expected_team, expected_sandbox_id):
    async def run():
        with pytest.raises(CloudResponseContractError):
            await call(resource(mode).connect, expected_sandbox_id, team_id=expected_team)
    asyncio.run(run())
    assert len(gateway.calls) == 1


@pytest.mark.parametrize("mode", ["sync", "async"])
@pytest.mark.parametrize("endpoint", ["sandbox-vpc.cn-hangzhou.aliyuncs.com", "sandbox.cn-hangzhou-vpc.aliyuncs.com"])
def test_private_pop_requires_private_receipt_for_automatic_data_and_ports(gateway, mode, endpoint):
    async def run():
        family = resource(mode, endpoint)
        public = await call(family.connect, gateway.sandbox_id, team_id="team")
        with pytest.raises(DataConnectionUnavailable):
            public.get_host(8080)
        with pytest.raises(DataConnectionUnavailable):
            public.with_options(sandbox_url="").get_host(8080)
        gateway.domain = "cn-hangzhou-vpc.e2b.fc.aliyuncs.com"
        private = await call(family.connect, gateway.sandbox_id, team_id="team")
        assert private.get_host(8080) == f"8080-{gateway.sandbox_id}.{gateway.domain}"
    asyncio.run(run())


def _reports_plugin(bind, **kwargs):
    class Reports(SandboxHandle):
        @property
        def reports(self):
            return self.data

    class AsyncReports(AsyncSandboxHandle):
        @property
        def reports(self):
            return self.data

    return DataPlanePlugin(sync=Reports, asynchronous=AsyncReports, bind=bind, bind_async=bind, **kwargs)


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_business_plugin_keeps_signed_control_and_skips_envd(gateway, mode):
    opened, closed = [], []

    class Reports:
        def __init__(self, connection):
            self.connection = connection
            opened.append(self)

        def close(self):
            closed.append((self, "sync"))

        async def aclose(self):
            closed.append((self, "async"))

    async def run():
        client = AgentSandbox(endpoint=ENDPOINT, credential=TestCredentials(), data_plane=_reports_plugin(Reports),
                              api_headers={"X-Cloud-Only": "control-value"}).with_options(request_timeout=12)
        family = client.AsyncSandbox if mode == "async" else client.Sandbox
        sb = await call(family.create, "tpl", team_id="team", timeout=123)
        assert not opened and not any(hasattr(sb, name) for name in ("files", "commands", "git", "pty"))
        (create, _), = gateway.calls
        assert create.url.path == "/pop/2026-12-15/teams/team/sandboxes"
        assert json.loads(create.content) == {"templateId": "tpl", "timeout": 123}
        assert create.headers["X-Cloud-Only"] == "control-value" and "Authorization" in create.headers
        assert sb.result.request_id == "test" and sb.sandbox_id == gateway.sandbox_id
        first = sb.reports
        assert first is sb.data and first.connection.request_timeout == 12
        assert first.connection.get_host(8080) == sb.get_host(8080) == f"8080-instance-1.{REGION_DOMAIN}"
        assert first.connection.traffic_access_token == "traffic-only"
        assert first.connection.access_token is first.connection.service_version is None
        assert "traffic-only" not in repr(first.connection)
        assert not any(hasattr(first.connection, name) for name in ("credential", "api_headers", "result"))
        view = sb.with_options(request_timeout=3)
        assert view.reports is not first and view.reports.connection.request_timeout == 3
        gateway.reject = "ConnectSandbox"
        with pytest.raises(CloudApiError):
            await call(sb.connect)
        assert sb.reports is first and not closed
        gateway.reject = None
        gateway.traffic = "new-traffic"
        assert await call(sb.connect) is sb and closed == [(first, mode)]
        current = sb.reports
        assert current.connection.traffic_access_token == "new-traffic"
        if mode == "async":
            async with sb:
                assert sb.data is current
            await sb.aclose()
        else:
            with sb:
                assert sb.data is current
            sb.close()
        assert closed == [(first, mode), (current, mode)]
        assert view.reports is opened[1]
        with pytest.raises(DataConnectionUnavailable, match="closed"):
            _ = sb.reports
        control = await call(family.connect, sb.sandbox_id, team_id="team", data_plane=None)
        assert not any(hasattr(control, name) for name in ("files", "commands", "data", "reports"))
        assert (await call(sb.kill)).request_id == "test"
        assert [req.headers.get("X-Acs-Action") for req, _ in gateway.calls] == [
            "CreateSandbox", "ConnectSandbox", "ConnectSandbox", "ConnectSandbox", "DeleteSandbox",
        ]
        await call(view.aclose if mode == "async" else view.close)

    asyncio.run(run())


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_default_handle_has_only_control_operations(gateway, mode):
    gateway.envd_version = "0.6.1"
    async def run():
        family = resource(mode)
        handle = await call(family.create, "tpl", team_id="team")
        assert handle.result.sandbox.envd_version == "0.6.1"
        assert handle.get_host(8080) == f"8080-instance-1.{gateway.domain}"
        for sb in (handle, handle.with_options(), family(connection=handle.result),
                   await call(handle.connect), await call(family.connect, gateway.sandbox_id, team_id="team")):
            for name in ("files", "commands", "pty", "git", "download_url", "upload_url", "is_running",
                         "get_mcp_url", "get_mcp_token", "envd_api_url", "envd_direct_url", "connection_config", "data"):
                assert not hasattr(sb, name)
        assert (await call(handle.kill)).request_id == "test"

    asyncio.run(run())
    assert [req.headers["X-Acs-Action"] for req, _ in gateway.calls] == [
        "CreateSandbox", "ConnectSandbox", "ConnectSandbox", "DeleteSandbox",
    ]


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_bound_reconnect_scopes_timeout_to_preparation(gateway, mode):
    from dataclasses import replace

    timeouts = []

    def prepare(ctx):
        timeouts.append(ctx.request_timeout)
        if len(timeouts) == 4:
            return replace(ctx, request_timeout=7)
        return replace(ctx, service_version=f"v{len(timeouts)}")

    async def prepare_async(ctx):
        return prepare(ctx)

    plugin = _reports_plugin(lambda ctx: ctx, prepare=prepare, prepare_async=prepare_async)

    async def run():
        sb = await call(resource(mode).create, "tpl", team_id="team", request_timeout=7, data_plane=plugin)
        assert sb.reports.request_timeout == 7
        assert await call(sb.connect, request_timeout=0.02) is sb
        assert sb.reports.request_timeout == 7 and sb.reports.service_version == "v2"
        await call(sb.connect)
        assert sb.reports.request_timeout == 7 and sb.reports.service_version == "v3"
        await call(sb.connect, request_timeout=0)
        with pytest.raises(ValueError, match="changed connection"):
            _ = sb.reports
        assert (await call(sb.kill)).request_id == "test"

    asyncio.run(run())
    assert timeouts == [7, 0.02, 7, 0]
    assert gateway.calls[1][0].extensions["timeout"]["read"] == 0.02


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_plugin_preparation_is_scoped_to_each_new_connection(gateway, mode):
    from dataclasses import replace
    prepared = []

    def prepare(ctx):
        prepared.append(ctx)
        if len(prepared) == 1:
            raise RuntimeError("service unavailable")
        if len(prepared) == 3:
            return replace(ctx, sandbox_id="another")
        return replace(ctx, service_version="v2")

    async def prepare_async(ctx):
        return prepare(ctx)

    plugin = _reports_plugin(lambda ctx: ctx, access="instance", prepare=prepare, prepare_async=prepare_async)
    async def run():
        family = resource(mode)
        sb = await call(family.create, "tpl", team_id="team", data_plane=plugin)
        assert sb.result.request_id == "test" and sb.sandbox_id == gateway.sandbox_id
        with pytest.raises(RuntimeError, match="service unavailable"):
            _ = sb.reports
        assert not hasattr(family(connection=sb.result), "reports")
        assert len(prepared) == 1
        assert prepared[0].traffic_access_token is None and prepared[0].access_token == gateway.token
        assert gateway.token not in repr(prepared[0])
        gateway.token = "replacement"
        assert await call(sb.connect) is sb
        assert sb.reports.access_token == "replacement"
        assert sb.with_options(request_timeout=12).reports.service_version == "v2"
        assert len(prepared) == 2
        await call(sb.connect)
        with pytest.raises(ValueError, match="changed connection"):
            _ = sb.reports
        assert (await call(sb.kill)).request_id == "test"

    asyncio.run(run())
    assert len(prepared) == 3 and len(gateway.calls) == 4


def test_one_plugin_per_handle_without_global_installation(gateway):
    class Documents(SandboxHandle):
        @property
        def files(self):
            return self.data

    plugin = _reports_plugin(lambda ctx: ctx)
    docs = DataPlanePlugin(sync=Documents, asynchronous=plugin.asynchronous,
                           bind=lambda ctx: SimpleNamespace(store=lambda: ctx.sandbox_id), bind_async=plugin.bind_async)
    family = resource("sync")
    for invalid in ([plugin, docs], "envd", object()):
        with pytest.raises(TypeError, match="one DataPlanePlugin"):
            family.create("tpl", team_id="team", data_plane=invalid)

    class OverridesKill(SandboxHandle):
        def kill(self):
            raise AssertionError

    from agent_sandbox_sdk.client import ControlSandbox

    class AlternateControl(ControlSandbox):
        def kill(self):
            raise AssertionError

    class IndirectOverride(SandboxHandle[str], AlternateControl):
        pass

    for cls in (OverridesKill, IndirectOverride):
        with pytest.raises(TypeError, match="kill"):
            DataPlanePlugin(sync=cls, asynchronous=plugin.asynchronous, bind=plugin.bind, bind_async=plugin.bind_async)
    assert not gateway.calls
    a = family.create("tpl", team_id="team", data_plane=docs)
    gateway.domain = "unconfirmed.example"
    b = family.connect(a.sandbox_id, team_id="team", data_plane=plugin)
    assert a.files.store() == gateway.sandbox_id and not hasattr(a, "reports")
    assert not hasattr(b, "files") and b.reports.traffic_access_token is None
    with pytest.raises(DataConnectionUnavailable):
        b.reports.get_host(8080)
    assert len(gateway.calls) == 2


def test_plugin_errors_never_replay_control_or_hide_success(gateway, caplog):
    attempts = []

    def fail():
        raise RuntimeError("private detail")

    def bind(ctx):
        attempts.append(ctx)
        if len(attempts) == 1:
            fail()
        return SimpleNamespace(close=fail)

    sb = resource("sync").create("tpl", team_id="team", data_plane=_reports_plugin(bind))
    with pytest.raises(RuntimeError, match="private detail"):
        _ = sb.reports
    assert sb.sandbox_id == gateway.sandbox_id and sb.reports is sb.data
    gateway.reject = "DeleteSandbox"
    with pytest.raises(CloudApiError):
        sb.kill()
    assert sb.reports is sb.data and len(attempts) == 2
    gateway.reject = None
    assert sb.kill().request_id == "test"
    assert "cleanup failed" in caplog.text and "private detail" not in caplog.text
    assert [r.method for r, _ in gateway.calls] == ["POST", "DELETE", "DELETE"]


def test_late_plugin_reconnect_cannot_reopen_a_closed_handle(gateway, monkeypatch):
    async def run():
        plugin = _reports_plugin(lambda ctx: ctx)
        sb = await resource("async").connect(gateway.sandbox_id, team_id="team", data_plane=plugin)
        send = httpx.AsyncClient.send

        async def after_close(*args, **kwargs):
            await sb.aclose()
            return await send(*args, **kwargs)

        monkeypatch.setattr(httpx.AsyncClient, "send", after_close)
        with pytest.raises(RuntimeError, match="changed"):
            await sb.connect()
        with pytest.raises(DataConnectionUnavailable, match="closed"):
            _ = sb.data

    asyncio.run(run())


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_plugin_selection_preserves_coroutine_detection_and_rejects_unknown_arguments(gateway, mode):
    family = resource(mode)
    plugin = _reports_plugin(lambda ctx: ctx)

    async def run():
        for method, args in ((family.create, ("tpl",)), (family.connect, (gateway.sandbox_id,))):
            assert inspect.iscoroutinefunction(method) is (mode == "async")
            with pytest.raises(TypeError, match="unknown_option"):
                await call(method, *args, team_id="team", unknown_option=True, data_plane=plugin)
            with pytest.raises(TypeError, match="one DataPlanePlugin"):
                await call(method, *args, team_id="team", data_plane=[plugin])

    asyncio.run(run())
    assert not gateway.calls


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_views_recheck_offline_routes_and_keep_service_versions(gateway, mode):
    from dataclasses import replace

    def prepare(ctx):
        return replace(ctx, service_version="business-v2")

    async def prepare_async(ctx):
        return prepare(ctx)

    async def run():
        client = AgentSandbox(endpoint=ENDPOINT, credential=TestCredentials(), data_plane=_reports_plugin(
            lambda ctx: ctx, prepare=prepare, prepare_async=prepare_async))
        family = client.Sandbox if mode == "sync" else client.AsyncSandbox
        sb = await call(family.create, "tpl", team_id="team")
        assert sb.with_options(request_timeout=4).data.service_version == "business-v2"
        local = family(connection=sb.result)
        assert local.data.domain is local.data.traffic_access_token is None
        routed = local.with_options(sandbox_url="https://" + sb.get_host(8080))
        assert routed.data.domain == REGION_DOMAIN and routed.data.traffic_access_token == "traffic-only"
        reset = routed.with_options(sandbox_url="")
        assert reset.data.domain is reset.data.traffic_access_token is None
        assert local.data.domain is None and routed.data.domain == REGION_DOMAIN
        assert len(gateway.calls) == 1

    asyncio.run(run())


def test_explicit_plugin_origin_cannot_follow_a_new_control_identity(gateway):
    plugin = _reports_plugin(lambda ctx: ctx, access="instance", trusted_origin="https://service.example")
    client = AgentSandbox(endpoint=ENDPOINT, credential=TestCredentials(), data_plane=plugin)
    assert client.with_options(request_timeout=5)
    for opts in ({}, {"api_url": "https://sandbox.cn-beijing.aliyuncs.com"}):
        with pytest.raises(ValueError, match="plugin endpoint"):
            client.with_options(credential=TestCredentials(), **opts)
    assert not gateway.calls
    # This is an existing instance, and only its management credentials change.
    sb = client.Sandbox.create("tpl", team_id="team")
    assert sb.with_options(credential=TestCredentials()).data.access_token == gateway.token


def test_cancelled_plugin_discovery_preserves_the_completed_write_identity(gateway):
    async def cancel(ctx):
        raise asyncio.CancelledError()

    async def run():
        plugin = _reports_plugin(lambda ctx: ctx, prepare_async=cancel)
        with pytest.raises(asyncio.CancelledError) as exc:
            await resource("async").create("tpl", team_id="team", data_plane=plugin)
        assert (exc.value.sandbox_id, exc.value.request_id) == (gateway.sandbox_id, "test")
        assert len(gateway.calls) == 1

    asyncio.run(run())


def test_cancelling_a_task_during_preparation_does_not_replay_creation(gateway):
    async def run():
        entered = asyncio.Event()

        async def prepare(ctx):
            entered.set()
            await asyncio.Future()

        plugin = _reports_plugin(lambda ctx: ctx, prepare_async=prepare)
        task = asyncio.create_task(resource("async").create("tpl", team_id="team", data_plane=plugin))
        await asyncio.wait_for(entered.wait(), timeout=3)
        task.cancel()
        with pytest.raises(asyncio.CancelledError) as exc:
            await task
        error = exc.value
        # Python 3.10 wraps the task's original cancellation on await.
        if not hasattr(error, "sandbox_id"):
            error = error.__context__
        assert (error.sandbox_id, error.request_id) == (gateway.sandbox_id, "test")
        assert task.cancelled() and len(gateway.calls) == 1

    asyncio.run(run())
