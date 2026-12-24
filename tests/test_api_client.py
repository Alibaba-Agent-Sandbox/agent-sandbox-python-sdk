import asyncio
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import httpx
import pytest
from alibabacloud_credentials.client import Client as CredentialClient
from alibabacloud_credentials.models import Config

from agent_sandbox_sdk import AgentSandbox, ApiClient, CloudApiError, ConnectionConfig


@contextmanager
def listener():
    captures = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            captures.append(self.headers)
            if self.path == "/health":
                self.send_response(204)
                self.end_headers()
                return
            self.send_response(403)
            self.send_header("X-Acs-Request-Id", "controlled-request")
            if self.headers.get("X-Child") and not self.headers.get("Cookie", "").endswith("from_child=1"):
                self.send_header("Set-Cookie", "from_child=1; Path=/")
            self.end_headers()
            self.wfile.write(b'{"code":"Denied","message":"fixture"}')

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}", captures
        finally:
            server.shutdown()
            thread.join()


def credential():
    return CredentialClient(Config(type="access_key", access_key_id="fixture-id", access_key_secret="fixture-secret"))


def test_connection_settings_merge_control_fields():
    cfg = ConnectionConfig(api_key="base", api_url="https://control.example", headers={"A": "1"})
    try:
        ConnectionConfig.set_integration("audit/fixture")
        result = cfg.get_api_params(
            request_timeout=0, retries=0, headers={"A": "2", "B": "3"}, api_headers={"A": "4"},
            api_key="", validate_api_key=False, domain="", api_url="", debug=False, proxy="http://proxy.example",
            sandbox_url="https://envd.example",
        )
        assert result == {
            "api_key": "", "validate_api_key": False, "api_url": "", "domain": "", "debug": False,
            "request_timeout": None, "headers": {"A": "4", "B": "3", "User-Agent": result["headers"]["User-Agent"]},
            "proxy": "http://proxy.example", "sandbox_url": "https://envd.example", "logger": None, "retries": 0,
        }
        assert "audit/fixture" in result["headers"]["User-Agent"] and cfg.headers["A"] == "1"
        assert cfg.get_request_timeout() == 60 and cfg.get_request_timeout(0) is None
    finally:
        ConnectionConfig.set_integration(None)


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_borrowed_client_views_use_real_scoped_signed_http(asynchronous):
    with listener() as (endpoint, captures):
        timeouts = []
        def record(req):
            timeouts.append(req.extensions["timeout"].copy())
        async def arecord(req):
            record(req)

        # Both httpx defaults would otherwise override the SDK's credentials.
        options = {"headers": {"X-Parent": "original", "X-API-Key": "foreign"},
                   "auth": ("foreign", "password"), "timeout": httpx.Timeout(7)}
        sync_http = httpx.Client(**options, event_hooks={"request": [record]})
        async_http = httpx.AsyncClient(**options, event_hooks={"request": [arecord]})
        api = ApiClient(ConnectionConfig(api_url=endpoint, api_key="standalone"))
        assert api.set_httpx_client(sync_http).get_httpx_client() is sync_http
        assert api.set_async_httpx_client(async_http).get_async_httpx_client() is async_http
        for key in ("E2B-Sandbox-Id", "E2B-Sandbox-Port"):
            with pytest.raises(ValueError, match="reserved"):
                api.with_headers({key: "caller"})
        child = api.with_headers({"X-Child": "branch"}).with_cookies({"session": "fixture"}).with_timeout(
            httpx.Timeout(5, connect=1.5, write=2, pool=3))
        base = AgentSandbox(endpoint=endpoint, credential=credential(), api_client=api)
        view = AgentSandbox(endpoint=endpoint, credential=credential(), api_client=child)
        async def exercise():
            try:
                for bound, kwargs in ((view, {}), (view, {"request_timeout": 0.75}), (base, {})):
                    with pytest.raises(CloudApiError) as err:
                        if asynchronous:
                            await bound.AsyncTeam.get_info("fixture", **kwargs)
                        else:
                            bound.Team.get_info("fixture", **kwargs)
                    assert err.value.status_code == 403 and err.value.request_id == "controlled-request"
            finally:
                await child.aclose()
                await api.aclose()
                assert not sync_http.is_closed and not async_http.is_closed
                sync_http.close()
                await async_http.aclose()
        asyncio.run(exercise())
        assert len(captures) == 3
        child_headers, second, parent_headers = captures
        assert "from_child=1" in second["Cookie"]
        assert child_headers["X-Parent"] == "original" and child_headers["X-Child"] == "branch"
        assert child_headers["Cookie"] == "session=fixture"
        assert parent_headers["X-Child"] is None and parent_headers["Cookie"] is None
        for header in captures:
            assert header["X-API-Key"] is None and header["Authorization"].startswith("ACS3-HMAC-SHA256 ")
        assert timeouts == [{"connect": 1.5, "read": 5, "write": 2, "pool": 3},
                            dict.fromkeys(("connect", "read", "write", "pool"), 0.75),
                            dict.fromkeys(("connect", "read", "write", "pool"), 7)]


def test_default_clients_cannot_send_origin_credentials_elsewhere():
    with listener() as (first, _), listener() as (second, foreign):
        api = ApiClient(ConnectionConfig(api_url=first, api_key="fixture")).with_cookies({"mark": "bound"})
        try:
            with pytest.raises(ValueError, match="configured origin"):
                api.get_httpx_client().get(second)
            with pytest.raises(ValueError, match="control origin"):
                AgentSandbox(endpoint=second, credential=credential(), api_client=api)
            assert foreign == []
        finally:
            api.close()


def test_explicit_none_timeout_and_borrowed_transport_survive_view_close():
    from httpx import MockTransport, Response

    class Borrowed(MockTransport):
        closed = False
        def close(self):
            self.closed = True

    def respond(request):
        assert all(limit is None for limit in request.extensions["timeout"].values())
        return Response(200, content=b"ok")
    transport = Borrowed(respond)
    api = ApiClient(ConnectionConfig(api_url="https://fixture.example"), transport, timeout=None,
                    verify_ssl=True, follow_redirects=False, raise_on_unexpected_status=True)
    view = api.with_headers({"Accept-Language": "zh"})
    try:
        assert api.raise_on_unexpected_status and view.get_httpx_client().get("/sample").content == b"ok"
        view.close()
        assert not transport.closed and api.get_httpx_client().get("/sample").content == b"ok"
    finally:
        api.close()
        assert not transport.closed
        transport.close()


def test_http_config_never_imports_ambient_plugin_identity(monkeypatch):
    monkeypatch.setenv("E2B_API_URL", "https://unrelated.example")
    monkeypatch.setenv("E2B_API_KEY", "foreign")
    monkeypatch.setenv("E2B_DOMAIN", "unrelated.example")
    monkeypatch.setenv("E2B_SANDBOX_URL", "https://data.unrelated.example")
    config = ConnectionConfig(domain="selected.example", headers={"user-agent": "explicit"})
    assert config.get_api_params()["api_url"] == "https://api.selected.example"
    assert config.get_api_params()["sandbox_url"] is None
    assert config.get_api_params()["api_key"] is None
    assert config.get_api_params()["headers"] == {"user-agent": "explicit"}
    assert ConnectionConfig().api_url is None
    with listener() as (endpoint, captures):
        api = ApiClient(ConnectionConfig(api_url=endpoint))
        try:
            api.get_httpx_client().get("/sample")
            header, = captures
            assert header.get("X-API-Key") is None
            assert header["User-Agent"].startswith("agent-sandbox-python-sdk/")
        finally:
            api.close()


@pytest.mark.parametrize("value", [False, -1, 1.5, "1"])
def test_invalid_retry_count_rejected_before_request(value):
    with pytest.raises(ValueError, match="retries"):
        ConnectionConfig(retries=value)
    with pytest.raises(ValueError, match="retries"):
        AgentSandbox(endpoint="https://control.example", retries=value)
