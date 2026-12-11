import asyncio
import json
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

import httpx
import pytest

from agent_sandbox_sdk import AgentSandbox, ApiClient, ConnectionConfig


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
                assert (await read(endpoint, "team-one"))[0].cpu_used_pct == 7.25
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
