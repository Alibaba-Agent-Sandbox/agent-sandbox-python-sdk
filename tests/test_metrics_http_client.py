import asyncio
import json
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

import httpx
import pytest

from agent_sandbox_sdk import (
    AgentSandbox, ApiClient, AsyncSandboxHandle, CloudApiError, CloudResponseContractError, ConnectionConfig,
    DataPlanePlugin, SandboxHandle, SandboxMetrics, UNSET, models,
)


@contextmanager
def metrics_service():
    captures = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            captures.append((urlsplit(self.path), self.headers))
            first = self.headers.get("X-Scope") and len(captures) == 1
            payload = {"code": "rate", "message": "slow"} if first else [{
                "timestamp": "2026-12-11T10:00:00Z", "timestampUnix": 1796983200,
                "cpuCount": 2, "cpuUsedPct": 7.25, "diskTotal": 16, "diskUsed": 4,
                "memTotal": 32, "memUsed": 11, "memCache": 3}]
            self.send_response(429 if first else 200)
            self.send_header("Content-Type", "application/json")
            if first:
                self.send_header("Retry-After", "0")
            self.end_headers()
            self.wfile.write(json.dumps(payload).encode())

        def log_message(self, *_args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}", captures
        finally:
            server.shutdown()
            thread.join()


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_metrics_use_scoped_client_and_retry_budget(asynchronous):
    with metrics_service() as (endpoint, same), metrics_service() as (other, foreign), metrics_service() as (proxy, proxied):
        timeouts = []
        def observe(req):
            timeouts.append(req.extensions["timeout"].copy())
        async def observe_async(req):
            observe(req)
        raw = (httpx.AsyncClient(event_hooks={"request": [observe_async]}) if asynchronous
               else httpx.Client(event_hooks={"request": [observe]}))
        api = ApiClient(ConnectionConfig(api_url=endpoint, api_key="standalone"))
        if asynchronous:
            api.set_async_httpx_client(raw)
        else:
            api.set_httpx_client(raw)
        phase = httpx.Timeout(7, connect=3, write=4, pool=5)
        scope = api.with_cookies({"team": "same-origin"}).with_headers({"X-Scope": "view"}).with_timeout(phase)
        client = AgentSandbox(endpoint=endpoint, api_client=scope)

        async def exercise():
            async def read(address, token, **opts):
                args = dict(api_url=address, api_key=token, retries=1, start=datetime.fromtimestamp(1.8, timezone.utc))
                if asynchronous:
                    return await client.AsyncSandbox.get_metrics("test-instance", **args, **opts)
                return client.Sandbox.get_metrics("test-instance", **args, **opts)
            try:
                sample, = await read(endpoint, "team-one")
                assert isinstance(sample, SandboxMetrics)
                assert sample.cpu_used_pct == 7.25
                assert sample.timestamp == datetime(2026, 12, 11, 10, 0, tzinfo=timezone.utc)
                assert (await read(endpoint, "team-one", request_timeout=2.5))[0].mem_used == 11
                assert (await read(other, "team-two"))[0].disk_used == 4
                assert (await read(endpoint, "team-one", proxy=proxy))[0].cpu_count == 2
                await scope.aclose()
                await api.aclose()
                assert not raw.is_closed
                response = await raw.get(endpoint + "/borrowed") if asynchronous else raw.get(endpoint + "/borrowed")
                assert response.is_success
            finally:
                if asynchronous:
                    await raw.aclose()
                else:
                    raw.close()

        asyncio.run(exercise())
        assert len(same) == 4 and len(foreign) == 1 and len(proxied) == 2
        for path, headers in same[:3] + proxied:
            assert path.path == "/sandboxes/test-instance/metrics" and path.query == "start=1"
            assert headers["X-Scope"] == "view" and headers["Cookie"] == "team=same-origin"
            assert headers["X-API-Key"] == "team-one" and headers.get("Authorization") is None
        assert proxied[0][0].netloc == urlsplit(endpoint).netloc
        foreign_header = foreign[0][1]
        assert foreign_header["X-API-Key"] == "team-two"
        assert foreign_header.get("X-Scope") is None and foreign_header.get("Cookie") is None
        assert timeouts[0] == phase.as_dict()
        assert all(0 < value <= 3 for value in timeouts[1].values())  # 429 uses remaining retry budget
        assert timeouts[2] == httpx.Timeout(2.5).as_dict()
        assert len(timeouts) == 4  # includes the final independent use of caller-owned transport


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize("with_scope", [False, True], ids=["standard", "scoped"])
def test_metrics_service_errors_retain_original_diagnostics(asynchronous, with_scope):
    payloads = (
        (403, {"code": 31, "message": "sample access denied", "requestId": "body-403",
               "details": {"policy": "metrics"}, "accessDeniedDetail": {"reason": "test"}}),
        (404, {"Code": "NoSamples", "Message": "history unavailable", "Details": [],
               "AccessDeniedDetail": None}),
        (404, None),
    )

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            status, body = self.server.outcomes.pop(0)
            self.send_response(status)
            self.send_header("x-acs-request-id", "header-id")
            self.send_header("X-Public-Trace", "readable")
            self.send_header("Set-Cookie", "test=value")
            self.end_headers()
            self.wfile.write(b"" if body is None else json.dumps(body).encode())

        def log_message(self, *_args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        server.outcomes = list(payloads)
        endpoint = f"http://127.0.0.1:{server.server_port}"
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        try:
            options = {}
            if with_scope:
                options["api_client"] = ApiClient(ConnectionConfig(api_url=endpoint, api_key="test"))
            client = AgentSandbox(endpoint=endpoint, **options)

            async def verify():
                resource = client.AsyncSandbox if asynchronous else client.Sandbox
                for index, (status, _) in enumerate(payloads):
                    with pytest.raises(CloudApiError) as failure:
                        result = resource.get_metrics("instance", api_url=endpoint, api_key="test", retries=0)
                        if asynchronous:
                            await result
                    error = failure.value
                    assert error.status_code == status
                    assert error.request_id == ("body-403" if status == 403 else "header-id")
                    assert error.headers["x-public-trace"] == "readable"
                    assert "set-cookie" not in error.headers
                    if status == 403:
                        assert (error.code, error.raw_code) == ("31", 31)
                        assert error.message == "sample access denied"
                        assert error.details == {"policy": "metrics"}
                        assert error.access_denied_detail == {"reason": "test"}
                    elif index == 1:
                        assert (error.code, error.raw_code) == ("NoSamples", "NoSamples")
                        assert error.message == "history unavailable"
                        assert error.details == [] and error.access_denied_detail is None
                        assert str(error) == "Sandbox instance not found"
                    else:
                        assert error.code is UNSET and error.raw_code is UNSET
                        assert error.details is UNSET and error.access_denied_detail is UNSET

            async def exercise():
                try:
                    await verify()
                finally:
                    if with_scope:
                        await options["api_client"].aclose()

            asyncio.run(exercise())
            assert not server.outcomes
        finally:
            server.shutdown()
            thread.join()


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_metrics_disable_retries_and_never_forward_a_foreign_team_key(asynchronous, monkeypatch):
    with metrics_service() as (endpoint, calls):
        monkeypatch.setenv("E2B_API_URL", "https://unrelated.example")
        monkeypatch.setenv("E2B_API_KEY", "foreign")
        client = AgentSandbox(endpoint=endpoint)
        resource = client.AsyncSandbox if asynchronous else client.Sandbox

        async def read(**opts):
            response = resource.get_metrics("id", api_url=endpoint, **opts)
            return await response if asynchronous else response

        with pytest.raises(ValueError, match="Team API key"):
            asyncio.run(read())
        assert not calls
        with pytest.raises(CloudApiError) as error:
            asyncio.run(read(api_key="selected", api_headers={"X-Scope": "test"}, retries=0))
        assert error.value.status_code == 429
        assert error.value.code == "rate"
        (url, headers), = calls
        assert url.query == ""
        assert headers["X-API-Key"] == "selected"
        assert headers.get("Authorization") is None


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_metrics_preserve_path_and_invalid_receipt_id(asynchronous):
    def respond(request):
        assert request.url.raw_path == b"/sandboxes/%2E%2E/metrics?end=0"
        assert all(v is None for v in request.extensions["timeout"].values())
        return httpx.Response(200, headers={"X-Request-Id": "malformed"}, json=[{"timestampUnix": 0}])

    api = ApiClient(ConnectionConfig(api_url="https://control.example"), httpx.MockTransport(respond))
    client = AgentSandbox(endpoint="https://control.example", api_client=api)
    resource = client.AsyncSandbox if asynchronous else client.Sandbox

    async def exercise():
        try:
            with pytest.raises(CloudResponseContractError) as error:
                result = resource.get_metrics("..", api_url="https://control.example", api_key="selected",
                                              request_timeout=0, end=datetime.fromtimestamp(0, timezone.utc))
                if asynchronous:
                    await result
            assert error.value.request_id == "malformed"
            assert error.value.field_path == "$[0].cpuCount"
        finally:
            await api.aclose()

    asyncio.run(exercise())


@pytest.mark.parametrize("use_plugin", [False, True], ids=["control", "custom"])
@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_bound_metrics_do_not_open_an_instance_service(asynchronous, use_plugin):
    def unexpected(connection):
        pytest.fail("The metrics API must not initialize a data-plane session")

    plugin = DataPlanePlugin(sync=SandboxHandle, asynchronous=AsyncSandboxHandle,
                             bind=unexpected, bind_async=unexpected)
    meta = models.ApiMetadata(status_code=200, headers={})
    info = models.SandboxConnectionInfo(
        api_metadata=meta, sandbox_id="sample", team_id="team", state="running", on_timeout="kill",
        auto_resume=False, domain="sandbox.example", access_token="instance-only", traffic_access_token="traffic-only",
    )
    receipt = models.SandboxConnectionResult(api_metadata=meta, sandbox=info, request_id="r", code="OK", message="")
    with metrics_service() as (endpoint, calls):
        client = AgentSandbox(endpoint=endpoint, data_plane=plugin if use_plugin else None)
        resource = client.AsyncSandbox if asynchronous else client.Sandbox
        instance = resource(connection=receipt)
        options = dict(api_url=endpoint, api_key="metrics-only")

        async def read():
            for call in (resource.get_metrics("sample", **options), instance.with_options().get_metrics(**options)):
                result = await call if asynchronous else call
                assert result[0].mem_total == 32

        asyncio.run(read())
        assert [url.path for url, _ in calls] == ["/sandboxes/sample/metrics"] * 2
        for _, headers in calls:
            assert headers["X-API-Key"] == "metrics-only"
            assert not ({"authorization", "x-access-token", "e2b-traffic-access-token"}
                        & {key.lower() for key in headers})
