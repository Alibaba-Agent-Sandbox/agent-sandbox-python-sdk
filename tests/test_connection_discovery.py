"""Exercise target control handles with a regional envd endpoint at the HTTP boundary."""

import asyncio
import inspect
import json
from types import SimpleNamespace

import httpx
import pytest
from e2b import SandboxException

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
                            token="instance-token", health=(204, {"X-Envd-Version": "0.6.1"}))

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
        if request.url.path == "/health":
            if isinstance(state.health, Exception):
                raise state.health
            status, headers = state.health
            return httpx.Response(status, headers=headers)
        if request.url.path.endswith("/metrics"):
            return httpx.Response(200, json=[])
        assert request.url.path == "/files" and request.headers["X-Access-Token"] == state.token
        return httpx.Response(200, content=b"from-instance")

    # E2B supplies its own pyqwest transport while POP and /health use HTTPX's default.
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
        assert sb.envd_api_url == f"https://49983-instance-1.{gateway.domain}"
        assert await call(sandboxes.get_metrics, gateway.sandbox_id, api_key="team-key") == []

    asyncio.run(run())
    control, probe, metrics = (request for request, _ in gateway.calls)
    assert control.url.host == ENDPOINT and "Authorization" in control.headers
    assert probe.url.host == f"49983-instance-1.{gateway.domain}"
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
        _ = sb.files
    with pytest.raises(ValueError, match="regional Team-key API URL"):
        client.Sandbox.get_metrics(gateway.sandbox_id, api_key="team-key")
    (control, _), = gateway.calls
    assert control.url.host == endpoint and "Authorization" in control.headers


@pytest.mark.parametrize("mode", ["sync", "async"])
@pytest.mark.parametrize("reported_version", ["0.6.1", "0.6.1-microsandbox-20260602"])
def test_create_and_reconnect_return_working_native_files(gateway, mode, reported_version):
    gateway.health = 204, {"X-Envd-Version": reported_version}

    async def run():
        sb = await call(resource(mode).create, template_id="tpl", team_id="team", request_timeout=0.25)
        assert bytes(await call(sb.files.read, "/out", format="bytes")) == b"from-instance"
        assert sb.get_host(8080) == f"8080-instance-1.{REGION_DOMAIN}"
        old_files = sb.files
        gateway.token = "new-instance-token"
        assert await call(sb.connect) is sb
        assert sb.files is not old_files
        assert bytes(await call(sb.files.read, "/out", format="bytes")) == b"from-instance"
    asyncio.run(run())

    create, probe, read, connect, refresh, reread = (request for request, _ in gateway.calls)
    assert create.headers["X-Acs-Action"] == "CreateSandbox"
    assert connect.headers["X-Acs-Action"] == "ConnectSandbox"
    assert {used for _, used in gateway.calls} == {mode}
    for request, token in [(probe, "instance-token"), (refresh, "new-instance-token")]:
        assert str(request.url) == f"https://49983-instance-1.{REGION_DOMAIN}/health"
        assert request.method == "GET" and request.headers["X-Access-Token"] == token
        assert set(request.headers) == {"host", "x-access-token"}
    assert probe.extensions["timeout"]["read"] == 0.25
    assert read.headers["X-Access-Token"] != reread.headers["X-Access-Token"]


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_older_envd_preserves_native_version_gate(gateway, mode):
    gateway.health = 200, {"X-Envd-Version": "0.5.1"}

    async def run():
        sb = await call(resource(mode).connect, gateway.sandbox_id, team_id="team")
        assert bytes(await call(sb.files.read, "/out", format="bytes")) == b"from-instance"
        with pytest.raises(SandboxException, match="closing stdin"):
            await call(sb.commands.close_stdin, 7)
    asyncio.run(run())
    assert len(gateway.calls) == 3


@pytest.mark.parametrize("mode", ["sync", "async"])
@pytest.mark.parametrize("health", [
    (204, {}), (200, [("X-Envd-Version", "0.5.2"), ("X-Envd-Version", "0.6.1")]),
    (200, {"X-Envd-Version": "bad"}), (204, {"X-Envd-Version": "0.6.1-microsandbox-unknown"}),
    (204, {"X-Envd-Version": "0.6.1+unknown"}), (401, {"X-Envd-Version": "0.6.1"}),
    (307, {"Location": "https://elsewhere.invalid", "X-Envd-Version": "0.6.1"}),
    httpx.ReadTimeout("synthetic timeout"),
])
def test_unusable_health_result_preserves_control_and_manual_binding(gateway, mode, health):
    gateway.health = health

    async def run():
        sandboxes = resource(mode)
        sb = await call(sandboxes.connect, gateway.sandbox_id, team_id="team")
        assert sb.sandbox_id == gateway.sandbox_id
        with pytest.raises(DataConnectionUnavailable) as failure:
            _ = sb.commands
        assert failure.value.missing_fields == ("envd_version",)
        manual = sandboxes(connection=sb.result, envd_url=sb.envd_api_url, envd_version="0.6.1")
        assert bytes(await call(manual.files.read, "/out", format="bytes")) == b"from-instance"
        await call(sb.kill)
    asyncio.run(run())

    actions = [req.headers.get("X-Acs-Action", req.url.path) for req, _ in gateway.calls]
    assert actions == ["ConnectSandbox", "/health", "/files", "DeleteSandbox"]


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
        sb = await call(resource(mode, endpoint).create, team_id="team", template_id="tpl")
        with pytest.raises(DataConnectionUnavailable):
            _ = sb.files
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
        public = await call(family.connect, gateway.sandbox_id, team_id="team",
                            envd_url="https://sandbox.cn-hangzhou-vpc.e2b.fc.aliyuncs.com")
        assert public.envd_api_url.startswith("https://sandbox.cn-hangzhou-vpc.")
        with pytest.raises(DataConnectionUnavailable):
            public.get_host(8080)
        with pytest.raises(DataConnectionUnavailable):
            public.with_options(sandbox_url="").get_mcp_url()
        gateway.domain = "cn-hangzhou-vpc.e2b.fc.aliyuncs.com"
        private = await call(family.connect, gateway.sandbox_id, team_id="team")
        assert private.get_host(8080) == f"8080-{gateway.sandbox_id}.{gateway.domain}"
        assert private.envd_api_url == f"https://49983-{gateway.sandbox_id}.{gateway.domain}"
    asyncio.run(run())


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_route_conflict_after_create_keeps_receipt_identity(gateway, mode):
    async def run():
        with pytest.raises(CloudResponseContractError) as caught:
            await call(resource(mode).create, "tpl", team_id="team",
                       envd_url=f"https://49983-different.{gateway.domain}")
        assert caught.value.sandbox_id == gateway.sandbox_id
        assert caught.value.request_id == "test"
        assert "different instance" in caught.value.message
        assert len(gateway.calls) == 1
    asyncio.run(run())


@pytest.mark.parametrize("mode", ["sync", "async"])
@pytest.mark.parametrize("endpoint,override,discover", [
    ("sandbox.custom.example", None, False), (ENDPOINT, None, True), (ENDPOINT, "0.6.1", False),
])
def test_unknown_envd_build_preserves_receipt_and_control(gateway, mode, endpoint, override, discover):
    gateway.envd_version = "unrecognized-build"

    async def run():
        sb = await call(resource(mode, endpoint).create, "tpl", team_id="team", envd_version=override)
        assert sb.result.sandbox.envd_version == gateway.envd_version
        assert sb.sandbox_id == gateway.sandbox_id and sb.result.api_metadata.request_id == "test"
        if discover or override is not None:
            assert sb.commands is not None
        else:
            with pytest.raises(DataConnectionUnavailable):
                _ = sb.commands
        await call(sb.kill)

    asyncio.run(run())
    actions = [req.headers.get("X-Acs-Action", req.url.path) for req, _ in gateway.calls]
    assert actions == ["CreateSandbox", *(["/health"] if discover else []), "DeleteSandbox"]


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_known_build_on_receipt_needs_no_health_probe(gateway, mode):
    gateway.envd_version = "0.6.1-microsandbox-20260602"

    async def run():
        sb = await call(resource(mode, ENDPOINT).create, "tpl", team_id="team")
        assert sb.result.sandbox.envd_version == gateway.envd_version
        assert str(sb._binding.version) == "0.6.1"
        assert sb.commands is not None
        await call(sb.kill)

    asyncio.run(run())
    assert [req.headers.get("X-Acs-Action") for req, _ in gateway.calls] == ["CreateSandbox", "DeleteSandbox"]


def _reports_plugin(bind, *, uses_envd=False):
    class Reports(SandboxHandle):
        @property
        def reports(self):
            return self.data

    class AsyncReports(AsyncSandboxHandle):
        @property
        def reports(self):
            return self.data

    return DataPlanePlugin(sync=Reports, asynchronous=AsyncReports, bind=bind, bind_async=bind, uses_envd=uses_envd)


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
        assert first.connection.envd_access_token is first.connection.envd_url is None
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
def test_envd_plugin_uses_discovered_version_and_new_token_on_reconnect(gateway, mode):
    plugin = _reports_plugin(lambda ctx: ctx, uses_envd=True)
    gateway.health = 204, {"X-Envd-Version": "0.6.1-microsandbox-20260602"}

    async def run():
        family = resource(mode)
        sb = await call(family.create, "tpl", team_id="team", data_plane=plugin)
        first = sb.reports
        assert first.envd_version == "0.6.1" and first.require_envd_auth
        assert first.envd_access_token == gateway.token and first.traffic_access_token is None
        assert first.envd_url == f"https://49983-instance-1.{REGION_DOMAIN}"
        assert first.envd_access_token not in repr(first)
        gateway.envd_version, gateway.token = "0.6.2", "new-token"
        assert await call(sb.connect) is sb
        assert sb.reports.envd_version == "0.6.2" and sb.reports.envd_access_token == "new-token"
        assert sb.reports is not first
        other = await call(family.connect, gateway.sandbox_id, team_id="team")
        assert callable(other.files.write) and not hasattr(other, "reports")
        assert [req.headers.get("X-Acs-Action", req.url.path) for req, _ in gateway.calls] == [
            "CreateSandbox", "/health", "ConnectSandbox", "ConnectSandbox",
        ]
        with pytest.raises(CloudResponseContractError, match="different instance"):
            await call(family.connect, gateway.sandbox_id, team_id="team", data_plane=plugin,
                       envd_url=f"https://49983-other.{REGION_DOMAIN}")

    asyncio.run(run())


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
