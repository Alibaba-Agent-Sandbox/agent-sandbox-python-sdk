"""Exercise the installed public client across signed control and native E2B HTTP."""

import asyncio
import base64
import inspect
import json
import threading
from email import policy
from email.parser import BytesParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

import pytest
from e2b import InvalidArgumentException, wait_for_port

from agent_sandbox_sdk import (
    AgentSandbox, CloudResponseContractError, DataConnectionUnavailable, FileContent,
    PreviewUnsupportedError, __version__,
)


class DemoCredentials:
    def get_credential(self):
        return SimpleNamespace(access_key_id="fixture-id", access_key_secret="fixture-secret",
                               security_token=None, provider_name="fixture")

    async def get_credential_async(self):
        return self.get_credential()


class Service(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, status, content=None):
        body = content if isinstance(content, bytes) else (json.dumps(content).encode() if content is not None else b"")
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Content-Type", "application/octet-stream" if isinstance(content, bytes) else "application/json")
        self.end_headers()
        self.wfile.write(body)

    def dispatch(self):
        parsed = urlsplit(self.path)
        length = int(self.headers.get("Content-Length", 0))
        payload = self.rfile.read(length)
        if parsed.path == "/files":
            assert self.headers.get("X-Access-Token") == "instance-token"
            assert self.headers.get("X-Demo-Cloud") is None
            assert self.headers.get("Authorization", "").startswith("ACS3-") is False
            path = parse_qs(parsed.query)["path"][0]
            if self.command == "GET":
                return self.reply(200, self.server.files[path])
            content_type = self.headers.get("Content-Type", "")
            if content_type.startswith("multipart/form-data"):
                message = BytesParser(policy=policy.default).parsebytes(
                    f"Content-Type: {content_type}\r\n\r\n".encode() + payload
                )
                part, = message.iter_parts()
                assert part.get_param("name", header="content-disposition") == "file"
                payload = part.get_payload(decode=True)
            else:
                assert content_type == "application/octet-stream"
            self.server.files[path] = payload
            return self.reply(200, [{"name": Path(path).name, "path": path, "type": "file"}])
        action = self.headers["x-acs-action"]
        assert self.headers["Authorization"].startswith("ACS3-HMAC-SHA256 ")
        assert not self.headers.get("X-Access-Token")
        data = json.loads(payload) if payload else None
        self.server.calls.append((action, parsed.path, data))
        if action == "ListTeams":
            return self.reply(200, {"pageNumber": 1, "pageSize": 1, "total": 1, "teams": [{"teamID":"team", "teamName":"example"}]})
        if action in ("createSandbox", "connectSandbox"):
            assert parsed.path.startswith("/pop/2026-08-20/teams/team/sandboxes")
            if action == "createSandbox":
                assert data == {"templateID": "template", "envVars": {"LANG": "C"}}
            team_id = "unexpected" if self.server.wrong_team else "team"
            return self.reply(200, {"success": True, "httpStatusCode": 200, "code": "OK",
                                    "message": "", "requestId": "request",
                                    "sandbox": {"teamID": team_id, "sandboxID": "instance", "state": "running",
                                                "onTimeout": "kill", "autoResume": False,
                                                "accessToken": "instance-token", "domain": "example.test"}})
        if action == "deleteSandbox":
            assert parsed.path == "/pop/2026-08-20/teams/team/sandboxes/instance"
            return self.reply(200)
        self.reply(404, {"code":"Unsupported"})

    do_DELETE = do_POST = do_GET = dispatch


@pytest.fixture
def service():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Service)
    server.calls, server.files, server.wrong_team = [], {}, False
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
    thread.start()
    url = f"http://127.0.0.1:{server.server_port}"
    try:
        yield server, url, AgentSandbox(endpoint=url, credential=DemoCredentials(),
                                       api_headers={"X-Demo-Cloud": "only-on-control"}, request_timeout=4)
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def test_bound_tasks_and_file_sources(service, tmp_path):
    _, _, client = service
    assert client.Team.list(page_size=1).next_items()[0].team_name == "example"
    assert asyncio.run(client.AsyncTeam.list(page_size=1).next_items())[0].team_id == "team"
    assert {key for key in vars(client) if "Sandbox" in key} == {"Sandbox", "AsyncSandbox"}
    for cls in (client.Sandbox, client.AsyncSandbox):
        assert not hasattr(cls, "run_code")
        assert "template_id" in inspect.signature(cls.create).parameters
    cert = tmp_path / "chain.pem"
    cert.write_bytes(b"pem\r\n")
    assert FileContent.from_path(cert, encoding="ascii") == "pem\r\n"
    assert FileContent.from_base64(base64.b64encode(cert.read_bytes()), encoding="ascii") == "pem\r\n"
    with FileContent.open(cert) as source:
        assert source.read() == cert.read_bytes()
    assert source.closed


def test_template_builder_preserves_order_and_snapshot(service):
    _, _, client = service
    first = client.Template().from_image("registry/app", username="reader", password="fixture-password")
    assert first.set_workdir("/app") is first
    assert first.set_envs({"MODE": "", "LANG": "C"}).run_cmd(["one", "two"], user="app") is first
    final = first.set_start_cmd("serve", wait_for_port(8000))
    first.set_user("other")
    config = final._to_config()
    assert config["steps"] == [{"type":"WORKDIR", "args":["/app"]}, {"type":"ENV","args":["MODE","","LANG","C"]},
                               {"type":"RUN","args":["one && two","app"]}]
    assert config["start_command"] == "serve" and "8000" in config["ready_command"]
    assert "fixture-password" not in repr(first)
    config["steps"].clear()
    assert len(final._to_config()["steps"]) == 3
    assert client.AsyncTemplate().from_image("base")._to_config() == {"image":"base"}
    with pytest.raises(InvalidArgumentException):
        client.Template().from_image("base", password="only")


def test_branch_control_contract(service):
    server, url, client = service
    if __version__ == "0.0.1rc0":
        with pytest.raises(PreviewUnsupportedError) as exc:
            client.Sandbox.create(template_id="template", team_id="team")
        assert exc.value.operation_id == "createSandbox" and server.calls == []
        return
    assert __version__ == "0.0.1"
    sb = client.Sandbox.create(template_id="template", team_id="team", env_vars={"LANG":"C"})
    try:
        assert isinstance(sb, client.Sandbox) and sb.sandbox_id == "instance"
        with pytest.raises(DataConnectionUnavailable):
            _ = sb.files
        bound = client.Sandbox(connection=sb.result, envd_url=url, envd_version="0.6.1")
        old_files = bound.files
        old_files.write("/work/item", FileContent.from_base64("AAEC"))
        assert bytes(old_files.read("/work/item", format="bytes")) == b"\x00\x01\x02"
        previous = bound.result
        server.wrong_team = True
        with pytest.raises(CloudResponseContractError):
            bound.connect()
        assert bound.result is previous and bound.files is old_files
        server.wrong_team = False
        assert bound.connect() is bound and bound.result is not previous
        with pytest.raises(DataConnectionUnavailable):
            _ = bound.files
        assert bytes(old_files.read("/work/item", format="bytes")) == b"\x00\x01\x02"
        with pytest.raises(TypeError):
            sb.kill(team_id="other")
        assert "team_id" not in inspect.signature(sb.kill).parameters
    finally:
        sb.kill()
    assert [action for action, _, _ in server.calls] == ["createSandbox","connectSandbox","connectSandbox","deleteSandbox"]


def test_async_target_handle(service):
    _, url, client = service
    if __version__ == "0.0.1rc0":
        with pytest.raises(PreviewUnsupportedError):
            asyncio.run(client.AsyncSandbox.connect("instance", team_id="team"))
        return

    async def use():
        sb = await client.AsyncSandbox.connect("instance", team_id="team")
        assert isinstance(sb, client.AsyncSandbox)
        bound = client.AsyncSandbox(connection=sb.result, envd_url=url, envd_version="0.6.1")
        await bound.files.write("/async", b"data")
        assert bytes(await bound.files.read("/async", format="bytes")) == b"data"
        assert await bound.connect() is bound
        with pytest.raises(DataConnectionUnavailable):
            _ = bound.commands
        await sb.kill()
    asyncio.run(use())
