"""Run the published E2B clients against a local envd HTTP/Connect fixture."""

import asyncio
import base64
import binascii
import inspect
import json
import struct
import threading
from email import policy
from email.parser import BytesParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from e2b import AsyncSandbox as UpstreamAsync
from e2b import PtySize
from e2b import Sandbox as Upstream
from e2b.api.client.models.sandbox import Sandbox as CurrentCreateResponse
from e2b.exceptions import AuthenticationException, TemplateException
from e2b.sandbox_sync.commands.command import Commands
from e2b.sandbox_sync.commands.pty import Pty
from e2b.sandbox_sync.filesystem.filesystem import Filesystem

from agent_sandbox_sdk import AgentSandbox, DataConnectionUnavailable, FileContent
from agent_sandbox_sdk import _version
from agent_sandbox_sdk._data import CurrentSandboxConnection
from agent_sandbox_sdk.client import AsyncSandbox, Sandbox
from agent_sandbox_sdk._models import ApiMetadata, SandboxConnectionInfo, SandboxConnectionResult


def _connection(token="instance-token"):
    metadata = ApiMetadata(status_code=200, headers={})
    sandbox = SandboxConnectionInfo(
        api_metadata=metadata, state="running", on_timeout="kill", auto_resume=False,
        sandbox_id="test-instance", team_id="test-team", access_token=token,
        domain="sandbox.example", traffic_access_token="business-port-only",
    )
    return SandboxConnectionResult(
        api_metadata=metadata, sandbox=sandbox, success=True, code="OK", message="",
        http_status_code=200, request_id="fixture",
    )


def _handle(cls, url, *, version="0.6.1", direct=None):
    client = AgentSandbox(endpoint="sandbox.example")
    return getattr(client, cls.__name__)(
        connection=_connection(), envd_url=url, envd_version=version, envd_direct_url=direct
    )


def _frame(flags, payload):
    encoded = json.dumps(payload).encode()
    return struct.pack(">BI", flags, len(encoded)) + encoded


class _EnvdFixture(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _reply(self, payload, content_type="application/json", status=200):
        if not isinstance(payload, bytes):
            payload = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def _authorized(self):
        self.server.calls.append((self.path, dict(self.headers.items())))
        if (
            self.headers.get("X-Access-Token") == self.server.token
            and self.headers.get("E2B-Sandbox-Id") == "test-instance"
            and self.headers.get("E2B-Sandbox-Port") == "49983"
        ):
            return True
        self._reply({"message": "invalid envd token"}, status=401)
        return False

    def _read_body(self):
        if self.headers.get("Transfer-Encoding", "").lower() != "chunked":
            return self.rfile.read(int(self.headers.get("Content-Length", "0")))
        parts = []
        while True:
            size = int(self.rfile.readline().split(b";")[0], 16)
            if size == 0:
                self.rfile.readline()
                return b"".join(parts)
            parts.append(self.rfile.read(size))
            self.rfile.readline()

    def do_GET(self):
        if not self._authorized():
            return
        url = urlsplit(self.path)
        if url.path == "/health":
            self._reply({}, status=self.server.health_status)
        elif url.path == "/files":
            path = parse_qs(url.query)["path"][0]
            self._reply(self.server.files[path], "application/octet-stream")
        else:
            self._reply({}, status=404)

    def do_POST(self):
        if not self._authorized():
            return
        body = self._read_body()
        url = urlsplit(self.path)
        if url.path == "/process.Process/Start":
            # Connect streaming JSON uses a five-byte header per message.
            request = json.loads(body[5:])
            assert request["process"]["cmd"] == "/bin/bash"
            assert request["process"]["args"][-1] == "printf ready"
            response = b"".join((
                _frame(0, {"event": {"start": {"pid": 17}}}),
                _frame(0, {"event": {"data": {"stdout": "cmVhZHk="}}}),
                _frame(0, {"event": {"end": {"exitCode": 0}}}),
                _frame(2, {}),
            ))
            self._reply(response, "application/connect+json")
        elif url.path == "/process.Process/Update":
            assert json.loads(body) == {"process": {"pid": 17}, "pty": {"size": {"cols": 80, "rows": 24}}}
            self._reply({})
        elif url.path == "/files":
            mime_type = self.headers["Content-Type"]
            if mime_type.startswith("multipart/form-data"):
                message = BytesParser(policy=policy.default).parsebytes(
                    f"Content-Type: {mime_type}\r\n\r\n".encode() + body
                )
                entries = [(part.get_filename(), part.get_payload(decode=True)) for part in message.iter_parts()]
            else:
                assert mime_type == "application/octet-stream"
                entries = [(parse_qs(url.query)["path"][0], body)]
            self.server.files.update(entries)
            self._reply([{"name": Path(path).name, "path": path, "type": "file"} for path, _ in entries])
        else:
            self._reply({}, status=404)


@pytest.fixture
def envd():
    server = ThreadingHTTPServer(("127.0.0.1", 0), _EnvdFixture)
    server.token = "instance-token"
    server.health_status = 200
    server.files = {}
    server.calls = []
    server.url = f"http://127.0.0.1:{server.server_port}"
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
    thread.start()
    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def test_native_process_stream_pty_and_credentials(envd, monkeypatch):
    monkeypatch.setenv("E2B_DEBUG", "true")
    monkeypatch.setenv("E2B_API_KEY", "unrelated-control-key")
    monkeypatch.setenv("E2B_SANDBOX_URL", "https://unused.invalid")
    sb = _handle(Sandbox, envd.url)
    assert type(sb.commands) is Commands and type(sb.pty) is Pty and type(sb.files) is Filesystem
    stdout = []
    result = sb.commands.run("printf ready", on_stdout=stdout.append)
    assert (result.stdout, result.exit_code, stdout) == ("ready", 0, ["ready"])
    sb.pty.resize(17, PtySize(cols=80, rows=24))
    assert sb.is_running()
    envd.health_status = 502
    assert not sb.is_running()
    envd.token = "rotated-token"
    with pytest.raises(AuthenticationException):
        sb.is_running()
    for _, headers in envd.calls:
        assert "unrelated-control-key" not in headers.values()
        assert "business-port-only" not in headers.values()


def test_local_upload_multipart_batch_and_download_stream(envd, tmp_path):
    sb = _handle(Sandbox, envd.url)
    local = tmp_path / "input.bin"
    local.write_bytes(b"\x00\xffbytes")
    with FileContent.open(local) as source:
        uploaded = sb.files.write("/work/blob", source)
        assert not source.closed
    assert source.closed and uploaded.path == "/work/blob"
    assert sb.files.read("/work/blob", format="bytes") == local.read_bytes()
    with sb.files.read("/work/blob", format="stream") as download:
        assert b"".join(download) == local.read_bytes()
    written = sb.files.write_files([
        {"path": "/work/a", "data": str(local)},
        {"path": "/work/b", "data": FileContent.from_base64("QQA=")},
    ])
    assert [item.path for item in written] == ["/work/a", "/work/b"]
    assert envd.files["/work/a"] == str(local).encode() and envd.files["/work/b"] == b"A\0"
    calls = len(envd.calls)
    with pytest.raises(TemplateException):
        sb.files.write("/work/new", b"no", metadata={"k": "v"})
    assert len(envd.calls) == calls


def test_async_files_and_native_process(envd, tmp_path):
    async def run():
        sb = _handle(AsyncSandbox, envd.url)
        assert await sb.is_running()
        assert (await sb.commands.run("printf ready")).stdout == "ready"
        local = tmp_path / "async-data"
        local.write_bytes(b"async\x00")
        with FileContent.open(local) as source:
            await sb.files.write("/work/data", source)
        stream = await sb.files.read("/work/data", format="stream")
        async with stream:
            assert b"".join([chunk async for chunk in stream]) == b"async\0"
    asyncio.run(run())


def test_connection_refresh_and_independent_direct_origin(envd):
    sb = _handle(Sandbox, envd.url)
    first = sb.files
    assert sb.is_running()
    with pytest.raises(DataConnectionUnavailable) as exc:
        sb.upload_url("/work/a")
    assert exc.value.missing_fields == ("envd_direct_url",)

    direct = "https://49983-test-instance.sandbox.example"
    sb._bind_data(_connection("rotated"), envd_version="0.5.2", envd_url=envd.url, envd_direct_url=direct)
    assert sb.files is not first
    signed = urlsplit(sb.download_url("/work/a b", use_signature_expiration=30))
    params = parse_qs(signed.query)
    assert signed.hostname == "49983-test-instance.sandbox.example" and signed.path == "/files"
    assert params["path"] == ["/work/a b"] and "signature" in params
    assert "rotated" not in signed.query
    assert sb.get_host(8000) == "8000-test-instance.sandbox.example"
    with pytest.raises(AuthenticationException):
        sb.is_running()
    assert first.write("/old-snapshot", b"old").path == "/old-snapshot"

    sb._bind_data(_connection())
    assert sb.sandbox_id == "test-instance" and sb.team_id == "test-team"
    with pytest.raises(DataConnectionUnavailable) as exc:
        _ = sb.files
    assert set(exc.value.missing_fields) == {"envd_version", "envd_url"}
    with pytest.raises(DataConnectionUnavailable):
        sb.get_host(8080)
    assert sb.traffic_access_token == "business-port-only"


def _current_response():
    return {
        "sandboxID": "test-instance", "clientID": "fixture", "templateID": "base",
        "domain": "sandbox.example", "envdVersion": "0.6.1",
        "envdAccessToken": "instance-token", "trafficAccessToken": "business-port-only",
    }


def test_current_response_adapter_scopes_management_and_uses_real_version(envd):
    payload = _current_response()
    connection = CurrentSandboxConnection.from_response(CurrentCreateResponse.from_dict(payload))
    assert connection == CurrentSandboxConnection.from_response(payload)
    assert payload["envdAccessToken"] not in repr(connection)
    assert not hasattr(connection, "team_id")
    sdk = AgentSandbox(endpoint="sandbox.example")
    if _version.TARGET_API:
        with pytest.raises(TypeError):
            sdk.Sandbox(connection=connection, envd_url=envd.url, envd_version="0.6.1")
        return
    sb = sdk.Sandbox(connection=connection, envd_url=envd.url)
    assert sb.result is connection and sb.is_running()
    assert sb.commands.run("printf ready").stdout == "ready"
    a = sdk.AsyncSandbox(connection=connection, envd_url=envd.url)
    assert asyncio.run(a.is_running())
    with pytest.raises(ValueError, match="disagrees"):
        sdk.Sandbox(connection=connection, envd_url=envd.url, envd_version="0.5.2")
    # A current response does not authenticate the Team or source of a POP mutation.
    with pytest.raises(DataConnectionUnavailable) as denied:
        sb.kill()
    assert denied.value.missing_fields == ("team_id",)


@pytest.mark.parametrize("field", ["sandboxID", "domain", "envdAccessToken", "envdVersion"])
def test_current_record_requires_actual_data_fields(field):
    response = _current_response()
    del response[field]
    with pytest.raises(ValueError, match=field):
        CurrentSandboxConnection.from_response(response)


@pytest.mark.parametrize("cls,native", [(Sandbox, Upstream), (AsyncSandbox, UpstreamAsync)])
def test_base_method_signatures(cls, native):
    for name in ("is_running", "get_host", "download_url", "upload_url"):
        method, expected = getattr(cls, name), getattr(native, name)
        assert inspect.signature(method) == inspect.signature(expected)
        assert inspect.iscoroutinefunction(method) == inspect.iscoroutinefunction(expected)
    assert not hasattr(cls, "run_code")


def test_file_sources_and_pem_newlines(tmp_path):
    pem = b"-----BEGIN CERTIFICATE-----\r\nfixture\r\n-----END CERTIFICATE-----\r\n"
    path = tmp_path / "certificate.pem"
    path.write_bytes(pem)
    assert FileContent.from_path(path) == pem
    assert FileContent.from_path(path, encoding="ascii") == pem.decode()
    assert FileContent.from_base64(base64.b64encode(pem), encoding="ascii") == pem.decode()
    with pytest.raises(IsADirectoryError):
        FileContent.from_path(tmp_path)
    pending = FileContent.open(tmp_path / "missing")
    with pytest.raises(FileNotFoundError), pending:
        pass
    for invalid in ("Zg", "Zg==\n", "Zg===", "-_==", "data:;base64,Wg==", "QUJD===="):
        with pytest.raises(binascii.Error):
            FileContent.from_base64(invalid)


@pytest.mark.parametrize("origin", [
    "http://external.example", "https://user:secret@example.invalid",
    "https://example.invalid?secret", "https://example.invalid#secret", "https://example.invalid:65536",
])
def test_invalid_origin_fails_before_a_data_request(origin):
    with pytest.raises(ValueError) as caught:
        _handle(Sandbox, origin)
    assert "secret" not in str(caught.value)


def test_e2b_port_route_must_match_the_bound_instance_and_envd_service():
    with pytest.raises(ValueError, match="different instance or service port"):
        _handle(Sandbox, "https://8000-test-instance.sandbox.example")
    with pytest.raises(ValueError, match="different instance or service port"):
        _handle(Sandbox, "https://49983-sibling.sandbox.example")
    with pytest.raises(ValueError, match="instance-specific"):
        _handle(Sandbox, "https://sandbox.sandbox.example", direct="https://sandbox.sandbox.example")
