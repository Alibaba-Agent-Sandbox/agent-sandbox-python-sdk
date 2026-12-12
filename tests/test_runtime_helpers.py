"""Exercise the public metric, MCP and model APIs over independent HTTP endpoints."""
import asyncio
import json
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import parse_qs, urlsplit

import pytest
from e2b import FileType, SandboxNotFoundException
from agent_sandbox_sdk import AgentSandbox, EntryInfo, ReadyCmd, WriteInfo
from agent_sandbox_sdk.models import ApiMetadata, SandboxConnectionInfo, SandboxConnectionResult


def test_default_build_logger_displays_entries_at_the_minimum_level(capsys):
    from agent_sandbox_sdk import LogEntry, default_build_logger
    from e2b import default_build_logger as upstream_logger

    assert default_build_logger is upstream_logger
    timestamp = datetime(2026, 12, 12, 9, 15, 7, tzinfo=timezone.utc)
    log = default_build_logger()
    log(LogEntry(timestamp, "debug", "skipped step"))
    log(LogEntry(timestamp, "info", "ready to run"))
    log = default_build_logger(min_level="warn")
    log(LogEntry(timestamp, "info", "below threshold"))
    log(LogEntry(timestamp, "error", "unavailable image"))
    output = capsys.readouterr().out
    assert "09:15:07" in output and "INFO" in output and "ready to run" in output
    assert "ERROR" in output and "unavailable image" in output
    assert "skipped step" not in output and "below threshold" not in output


@pytest.mark.parametrize("async_mode", [False, True])
def test_template_build_recipe_matches_fixed_upstream(tmp_path, async_mode):
    from e2b import AsyncTemplate, InvalidArgumentException, Template

    client = AgentSandbox(endpoint="https://sandbox.example.test")
    public = client.AsyncTemplate if async_mode else client.Template
    upstream = AsyncTemplate if async_mode else Template
    (tmp_path / "app.bin").write_bytes(b"A\0B")
    (tmp_path / "app.bin").chmod(0o644)
    (tmp_path / "account.json").write_text('{"project_id":"fixture"}\n')
    for recipe in (
        lambda b: b.skip_cache().from_aws_registry("image", "id", "fixture", "region"),
        lambda b: b.from_gcp_registry("image", "account.json"),
        lambda b: b.from_gcp_registry("image", {"project_id": "fixture"}),
        lambda b: b.from_template("mcp-gateway").add_mcp_server(["one", "two"]),
        lambda b: b.from_template("devcontainer").beta_dev_container_prebuild("/app x").beta_set_dev_container_start("/app x"),
        lambda b: b.from_dockerfile("FROM alpine:3\nARG BIN=app\nENV Z=2 A=1\nRUN echo ok\nCMD [\"sleep\",\"5\"]"),
        lambda b: b.from_image("app").copy("app.bin", "/app", gzip=False, mode=0o750).skip_cache().copy_items([
            {"src": ["app.bin"], "dest": "/work", "user": "app", "forceUpload": True,
             "mode": 0o644, "resolveSymlinks": True, "gzip": False},
        ]),
    ):
        ours = recipe(public(file_context_path=tmp_path, file_ignore_patterns=["*.skip"]))
        theirs = recipe(upstream(file_context_path=tmp_path, file_ignore_patterns=["*.skip"]))
        assert public.to_json(ours) == upstream.to_json(theirs)
        if ours._template._base_template is not None:
            with pytest.raises(ValueError):
                public.to_dockerfile(ours)
        else:
            assert public.to_dockerfile(ours) == upstream.to_dockerfile(theirs)
    with pytest.raises(InvalidArgumentException, match="Template.build"):
        ours._to_config()


def test_secret_placeholders_and_token_declarations():
    from agent_sandbox_sdk import Secret
    from e2b.exceptions import InvalidArgumentException

    assert Secret.fill("development.reader") == "${e2b.secrets.development.reader}"
    assert Secret.iam_token(audience="app/a", token_type="custom") == {
        "audience":"app/a", "token_type":"custom",
    }
    for name in ("", "{key}", "bad\n", "bad\u009f"):
        with pytest.raises(InvalidArgumentException):
            Secret.fill(name)


def test_ready_commands_and_signature_through_package():
    from agent_sandbox_sdk import (
        get_signature, wait_for_file, wait_for_port, wait_for_process, wait_for_timeout, wait_for_url,
    )
    base = AgentSandbox(endpoint="https://sandbox.example.test").Template().from_image("image")
    for command, expected in (
        (wait_for_file("/data/ready"), "[ -f /data/ready ]"),
        (wait_for_port(8080), '[ -n "$(ss -Htuln sport = :8080)" ]'),
        (wait_for_process("worker server"), "pgrep 'worker server' > /dev/null"),
        (wait_for_timeout(2500), "sleep 2"),
        (wait_for_url("http://localhost:8080/ready", 204), 'curl -s -o /dev/null -w "%{http_code}" http://localhost:8080/ready | grep -q "204"'),
    ):
        assert command.get_cmd() == base.set_ready_cmd(command)._to_config()["ready_command"] == expected
    assert get_signature("/reports/a b", "read", None, "unit-token") == {
        "signature": "v1_275Y9lFLPvtwGmbOMXjcai/X8FBDa7pNodp6+qgeiNU", "expiration": None,
    }
    with pytest.raises(ValueError):
        get_signature("/reports/a b", "read", None, None)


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
            if path.path == "/files":
                content_type, body = "text/plain", b"gateway-fixture\n"
            elif path.path == "/sandboxes/absent/metrics":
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
    return resource(connection=receipt, envd_url=origin, envd_version="0.6.1", envd_direct_url=origin)


@pytest.mark.parametrize("asynchronous", [False, True])
def test_metrics_and_gateway(asynchronous, http_endpoint, monkeypatch):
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
    with pytest.raises(SandboxNotFoundException):
        invoke(resource.get_metrics("absent", **opts))
    assert handle.get_mcp_url() == "https://50005-instance.cn-hangzhou.e2b.fc.aliyuncs.com/mcp"
    assert invoke(handle.get_mcp_token()) == invoke(handle.get_mcp_token()) == "gateway-fixture\n"
    file_requests = [(p, h) for p, h in calls if p.path == "/files"]
    (path, headers), = file_requests
    assert parse_qs(path.query)["path"] == ["/etc/mcp-gateway/.token"]
    assert headers.get("X-Access-Token") == "instance-only" and headers.get("X-API-Key") is None


def test_file_details_and_ready_command():
    payload = dict(name="link", path="/link", type="symlink", metadata={"purpose": "fixture"},
                   size=3, mode=511, permissions="rwxrwxrwx", owner="user", group="group",
                   modified_time="2026-12-11T12:00:00Z", symlink_target="dst")
    info = EntryInfo.from_dict(payload)
    assert (info.type, info.metadata, info.symlink_target, info.modified_time.tzinfo) == (
        FileType.SYMLINK, {"purpose": "fixture"}, "dst", timezone.utc)
    assert (info.size, info.mode, info.permissions, info.owner, info.group) == (3, 511, "rwxrwxrwx", "user", "group")
    with pytest.raises(KeyError):
        EntryInfo.from_dict({"name": "x", "path": "/x"})
    assert WriteInfo.from_dict({"name": "a", "path": "/a", "type": "file"}).type == FileType.FILE
    assert ReadyCmd("test -f /tmp/ready").get_cmd() == "test -f /tmp/ready"


def test_entry_json_field_types_and_subseconds():
    complete = dict(name="a", path="/a", type="file", size=0, mode=420, permissions="rw-r--r--",
                    owner="user", group="user", modifiedTime="2026-12-11T12:00:00.1Z")
    assert EntryInfo.from_dict(complete).modified_time.microsecond == 100000
    for key, value in (("metadata", {"a": None}), ("mode", -1), ("size", "0"),
                       ("name", 3), ("modifiedTime", "2026-12-11")):
        with pytest.raises((ValueError, TypeError)):
            EntryInfo.from_dict({**complete, key: value})


def test_metric_endpoint_options_preserve_matching_defaults(monkeypatch):
    from agent_sandbox_sdk._metrics import _options
    origin = "https://api.cn-hangzhou.e2b.fc.aliyuncs.com"
    monkeypatch.setenv("E2B_API_URL", origin + "/")
    monkeypatch.setenv("E2B_API_KEY", "bound-test-key")
    cli = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com", retries=1)
    options = _options(cli, None, {"api_url": origin + "/"})
    assert options["api_key"] == "bound-test-key" and options["retries"] == 1
    assert _options(cli, None, {"api_url": origin, "retries": 0})["retries"] == 0

    other = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com", api_key="bound-test-key",
                         api_key_team_id="other-team")
    with pytest.raises(ValueError, match="Team API key"):
        _options(other, bind(other.Sandbox, origin), {})


@pytest.mark.parametrize("asynchronous", [False, True])
def test_concurrent_mcp_read_uses_one_instance_request(asynchronous):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    started, release = Event(), Event()
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            requests.append(urlsplit(self.path))
            started.set()
            if not release.wait(5):
                self.send_error(500)
                return
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"test-mcp-token")

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        listener = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        listener.start()
        endpoint = f"http://127.0.0.1:{server.server_port}"
        client = AgentSandbox(endpoint=endpoint)
        try:
            if asynchronous:
                async def run():
                    handle = bind(client.AsyncSandbox, endpoint)
                    first = asyncio.create_task(handle.get_mcp_token())
                    assert await asyncio.to_thread(started.wait, 5)
                    second = asyncio.create_task(handle.get_mcp_token())
                    await asyncio.sleep(0)
                    release.set()
                    return await asyncio.gather(first, second)
                tokens = asyncio.run(run())
            else:
                handle = bind(client.Sandbox, endpoint)
                second_started = Event()

                def second_read():
                    second_started.set()
                    return handle.get_mcp_token()

                with ThreadPoolExecutor(max_workers=2) as pool:
                    first = pool.submit(handle.get_mcp_token)
                    assert started.wait(5)
                    second = pool.submit(second_read)
                    assert second_started.wait(5)
                    release.set()
                    tokens = [first.result(5), second.result(5)]
            assert tokens == ["test-mcp-token", "test-mcp-token"]
            assert len(requests) == 1
            assert parse_qs(requests[0].query) == {"path": ["/etc/mcp-gateway/.token"], "username": ["root"]}
        finally:
            release.set()
            server.shutdown()
            listener.join()
