"""Exercise the public instance metrics API over independent HTTP endpoints."""
import asyncio
import json
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import parse_qs, urlsplit

import pytest
from agent_sandbox_sdk import AgentSandbox, CloudApiError
from agent_sandbox_sdk.models import ApiMetadata, SandboxConnectionInfo, SandboxConnectionResult


@pytest.fixture
def http_endpoint():
    calls = []
    sample = dict(timestamp="2026-12-11T12:00:00Z", timestampUnix=1796990400, cpuCount=2,
                  cpuUsedPct=6.25, memUsed=8, memTotal=16, memCache=0, diskUsed=9, diskTotal=10)

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            path = urlsplit(self.path)
            calls.append((path, self.headers))
            status = 200
            content_type = "application/json"
            if path.path == "/sandboxes/absent/metrics":
                status, body = 404, b'{"code":404,"message":"missing"}'
            else:
                body = json.dumps([sample]).encode()
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}", calls
        finally:
            server.shutdown()
            thread.join()


def bind(resource, origin):
    meta = ApiMetadata(status_code=200, headers={})
    info = SandboxConnectionInfo(api_metadata=meta, state="running", on_timeout="kill", auto_resume=False,
                                 sandbox_id="instance", team_id="team", access_token="instance-only",
                                 domain="cn-hangzhou.e2b.fc.aliyuncs.com", traffic_access_token="traffic-only")
    receipt = SandboxConnectionResult(api_metadata=meta, sandbox=info, code="OK", message="", request_id="test")
    return resource(connection=receipt)


@pytest.mark.parametrize("asynchronous", [False, True])
def test_metrics_and_missing_instance(asynchronous, http_endpoint, monkeypatch):
    origin, calls = http_endpoint
    monkeypatch.setenv("E2B_API_KEY", "unrelated-env-key")
    monkeypatch.delenv("E2B_API_URL", raising=False)
    monkeypatch.delenv("E2B_DOMAIN", raising=False)
    cli = AgentSandbox(endpoint="https://sandbox.cn-hangzhou.aliyuncs.com")
    resource = cli.AsyncSandbox if asynchronous else cli.Sandbox
    def invoke(result):
        return asyncio.run(result) if asynchronous else result
    opts = dict(api_url=origin, api_key="metrics-only", domain="explicit.invalid", headers={"X-Old": "old"},
                api_headers={"X-Old": "override", "X-Trace": "test"}, request_timeout=3, retries=0,
                validate_api_key=False, debug=False, sandbox_url="http://localhost:3", proxy=None)
    start = datetime.fromtimestamp(-0.5, timezone.utc)
    end = datetime.fromtimestamp(5, timezone.utc)
    handle = bind(resource, origin)
    for result in (invoke(resource.get_metrics("instance", start, end, **opts)),
                   invoke(handle.get_metrics(start, end, **opts))):
        point, = result
        assert (point.cpu_count, point.cpu_used_pct, point.mem_used, point.mem_total, point.mem_cache,
                point.disk_used, point.disk_total, point.timestamp.year) == (2, 6.25, 8, 16, 0, 9, 10, 2026)
    for (path, headers) in calls:
        assert path.path == "/sandboxes/instance/metrics"
        assert parse_qs(path.query) == {"start": ["0"], "end": ["5"]}
        assert headers.get("X-API-Key") == "metrics-only" and headers.get("X-Old") == "override"
        assert headers.get("X-Trace") == "test"
        assert "X-Access-Token" not in headers and "Authorization" not in headers
    with pytest.raises(ValueError, match="Team API key"):
        invoke(resource.get_metrics("instance", api_url=origin))
    assert invoke(resource.get_metrics("instance", debug=True)) == []
    with pytest.raises(CloudApiError) as caught:
        invoke(resource.get_metrics("absent", **opts))
    assert caught.value.status_code == 404


def test_metric_endpoint_options_preserve_matching_defaults(monkeypatch):
    from agent_sandbox_sdk._metrics import _options
    origin = "https://api.cn-hangzhou.e2b.fc.aliyuncs.com"
    monkeypatch.setenv("E2B_API_URL", origin + "/")
    monkeypatch.setenv("E2B_API_KEY", "bound-test-key")
    cli = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com", retries=1)
    options = _options(cli, None, {"api_url": origin + "/"})
    assert options["api_key"] == "bound-test-key" and options["retries"] == 1
    assert _options(cli, None, {"api_url": origin, "retries": 0})["retries"] == 0
