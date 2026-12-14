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
from e2b import InvalidArgumentException, SandboxException, wait_for_port

from agent_sandbox_sdk import (
    AgentSandbox, CloudApiError, DataConnectionUnavailable, FileContent,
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
        if action == "CreateTemplate":
            if data["name"] == "recipe-values":
                return self.reply(400, {"code": "InvalidParameter", "requestId": "recipe-request"})
            return self.reply(200, {"code": "200", "message": "success", "templateID": "tpl"})
        if action == "ListSnapshots":
            query = parse_qs(parsed.query)
            self.server.queries.append(query)
            assert query["teamID"] == ["team"] and query["maxResults"] == ["1"]
            if "nextToken" not in query:
                return self.reply(200, {"snapshots": [{"snapshotID": "one", "teamID": "team"}], "nextToken": "b+c"})
            assert query["nextToken"] == ["b+c"]
            if self.server.fail_page:
                self.server.fail_page = False
                return self.reply(503, {"Code": "ServiceUnavailable"})
            return self.reply(200, {"snapshots": [{"snapshotID": "two", "teamID": "team"}]})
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

    do_DELETE = do_POST = do_GET = do_PUT = dispatch


@pytest.fixture
def service():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Service)
    server.calls, server.files, server.wrong_team = [], {}, False
    server.queries, server.fail_page = [], True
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
    assert client.Team.list(max_results=1).next_items()[0].name == "example"
    assert asyncio.run(client.AsyncTeam.list(max_results=1).next_items())[0].team_id == "team"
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


@pytest.mark.parametrize("async_resource", [False, True], ids=["sync", "async"])
def test_recipe_submission_and_terminal_branches(service, async_resource):
    server, _, client = service
    template = client.AsyncTemplate if async_resource else client.Template
    builder = template()
    recipe = builder.from_image("repo/image", username="reader", password=" ")
    assert recipe.set_user("app").set_workdir(Path("/opt/app")) is recipe
    assert recipe.set_envs({}).set_envs({"A": "1", "B": "2"}) is recipe
    assert recipe.run_cmd(["one", "two"], user="worker") is recipe
    ready_only = recipe.set_ready_cmd("check-early")
    recipe.run_cmd("three")
    started = recipe.set_start_cmd("serve", wait_for_port(8000))
    independent = builder.from_image("repo/other")

    # These seven helpers run locally, including on AsyncTemplate.
    assert server.calls == []
    early_steps = [
        {"type": "USER", "args": ["app"]},
        {"type": "WORKDIR", "args": ["/opt/app"]},
        {"type": "ENV", "args": ["A", "1", "B", "2"]},
        {"type": "RUN", "args": ["one && two", "worker"]},
    ]
    assert ready_only._to_config()["steps"] == early_steps
    assert started._to_config()["steps"] == early_steps + [{"type": "RUN", "args": ["three"]}]
    assert ready_only._to_config()["ready_command"] == "check-early"
    assert independent._to_config() == {"image": "repo/other"}

    for item in (ready_only, started, independent):
        def submit():
            result = template.create("demo", team_id="team", build_config=item)
            return asyncio.run(result) if async_resource else result

        assert submit().template.template_id == "tpl"
    configs = [entry[2]["runtimeConfig"]["sandboxConfig"] for entry in server.calls]
    assert [cfg["generation"] for cfg in configs] == [2, 2, 2]
    assert configs[0]["steps"] == early_steps and configs[0]["readyCommand"] == "check-early"
    assert configs[1]["startCommand"] == "serve" and "8000" in configs[1]["readyCommand"]
    assert configs[0]["registryConfig"]["authConfig"] == {"userName": "reader", "password": " "}
    assert configs[2]["image"] == "repo/other"


@pytest.mark.parametrize("async_resource", [False, True], ids=["sync", "async"])
def test_recipe_string_values_reach_template_service(service, async_resource):
    server, _, client = service
    template = client.AsyncTemplate if async_resource else client.Template
    recipe = (template().from_image("", username="", password="").set_user("").set_workdir(" ")
              .run_cmd(["echo", "\0"], user=" ").run_cmd("explicit", user="").run_cmd("omitted").set_start_cmd("", "  "))
    exported = json.loads(template.to_json(recipe))
    assert (exported["fromImage"], exported["startCmd"], exported["readyCmd"]) == ("", "", "  ")
    with pytest.raises(CloudApiError) as caught:
        result = template.create("recipe-values", team_id="team", template_type="layer", build_config=recipe)
        if async_resource:
            asyncio.run(result)
    assert (caught.value.code, caught.value.request_id) == ("InvalidParameter", "recipe-request")
    (action, _, body), = server.calls
    assert action == "CreateTemplate"
    config = body["runtimeConfig"]["sandboxConfig"]
    assert (config["image"], config["startCommand"], config["readyCommand"]) == ("", "", "  ")
    assert config["registryConfig"]["authConfig"] == {"userName": "", "password": ""}
    assert config["steps"] == [
        {"type": "USER", "args": [""]},
        {"type": "WORKDIR", "args": [" "]},
        {"type": "RUN", "args": ["echo && \0", " "]},
        {"type": "RUN", "args": ["explicit", ""]},
        {"type": "RUN", "args": ["omitted"]},
    ]


def test_file_content_closes_stream_on_error(tmp_path):
    path = tmp_path / "data.bin"
    content = b"\x00\xff"
    path.write_bytes(content)
    with pytest.raises(RuntimeError, match="caller stopped"):
        with FileContent.open(path) as stream:
            assert stream.read() == content
            raise RuntimeError("caller stopped")
    assert stream.closed


@pytest.mark.parametrize("async_resource", [False, True], ids=["sync", "async"])
def test_public_paginator_retries_same_page_and_stops(service, async_resource):
    server, _, client = service
    resource = client.AsyncSnapshot if async_resource else client.Snapshot
    page = resource.list(team_id="team", max_results=1)
    assert server.calls == [] and page.has_next

    async def read():
        async def advance():
            result = page.next_items()
            return await result if async_resource else result

        assert [item.snapshot_id for item in await advance()] == ["one"]
        previous = page.last_result
        with pytest.raises(CloudApiError) as error:
            await advance()
        assert error.value.status_code == 503 and error.value.code == "ServiceUnavailable"
        assert page.has_next and page.next_token == "b+c" and page.last_result is previous
        assert [item.snapshot_id for item in await advance()] == ["two"]
        assert not page.has_next and page.next_token is None
        with pytest.raises(SandboxException):
            await advance()

    asyncio.run(read())
    assert len(server.queries) == 3 and server.queries[1] == server.queries[2]


@pytest.mark.parametrize("async_mode", [False, True])
def test_custom_pop_origin_needs_a_sandbox_endpoint(service, async_mode):
    server, _, client = service
    with pytest.raises(PreviewUnsupportedError) as error:
        if async_mode:
            asyncio.run(client.AsyncSandbox.connect("instance", team_id="team"))
        else:
            client.Sandbox.create(template_id="template", team_id="team")
    assert error.value.operation_id == ("ConnectSandbox" if async_mode else "CreateSandbox")
    assert server.calls == []


@pytest.mark.parametrize("async_resource", [False, True], ids=["sync", "async"])
def test_image_and_run_helpers_match_upstream_and_reach_template_create(service, async_resource):
    from e2b import Template as FixedTemplate

    server, _, client = service
    template = client.AsyncTemplate if async_resource else client.Template
    native = FixedTemplate(file_context_path=".")
    local = template()
    dockerfile = local.from_dockerfile("FROM alpine:3 AS builder\nRUN echo ok")
    assert json.loads(template.to_json(dockerfile))["fromImage"] == "alpine:3"
    assert json.loads(template.to_json(local.from_image("alpine:3 AS builder")))["fromImage"] == "alpine:3 AS builder"
    images = ("debian", "ubuntu", "fedora", "alpine", "arch", "python", "node", "bun", "base")
    for name in images:
        for variant in ([()] if name == "base" else [(), ("chosen-tag",)]):
            method = "from_" + name + "_image"
            actual = getattr(local, method)(*variant)
            fixed = getattr(native, method)(*variant)
            assert template.to_json(actual) == FixedTemplate.to_json(fixed)
            assert template.to_dockerfile(actual) == FixedTemplate.to_dockerfile(fixed)

    def build(builder):
        recipe = builder.from_image("registry.example/image", username="test", password="fixture")
        recipe.remove(["/with space", "/second"], force=True, recursive=True, user="app")
        recipe.rename("/a'b", "/new file", force=True, user="app")
        recipe.make_dir(Path("/opt/app"), mode=0o750, user="root")
        recipe.make_symlink("/opt/app", "/app", user="root", force=True)
        recipe.set_user("app").set_workdir("/app").set_envs({"LANG": "C", "VALUE": "has spaces"})
        recipe.pip_install(g=False).pip_install(["pandas", "click"])
        recipe.npm_install(["a", "b"], g=True, dev=True).npm_install()
        recipe.bun_install("c", dev=True).bun_install(g=True)
        recipe.apt_install("git", no_install_recommends=True, fix_missing=True)
        recipe.git_clone("https://repo.example/path", Path("/app/src"), branch="release branch", depth=2, user="app")
        return recipe.set_start_cmd("serve", "test -f /ready")

    ours = build(local)
    reference = build(FixedTemplate(file_context_path="."))
    rendered = template.to_json(ours)
    assert rendered == FixedTemplate.to_json(reference)
    assert template.to_dockerfile(ours) == FixedTemplate.to_dockerfile(reference)
    assert server.calls == []
    result = template.create("helpers", team_id="team", build_config=ours)
    result = asyncio.run(result) if async_resource else result
    assert result.template.template_id == "tpl"
    signed = server.calls[0][2]["runtimeConfig"]["sandboxConfig"]
    expected = json.loads(rendered)
    assert signed["steps"] == [{"type": item["type"], "args": item["args"]} for item in expected["steps"]]
    assert signed["image"] == expected["fromImage"]
    assert (signed["startCommand"], signed["readyCommand"]) == (expected["startCmd"], expected["readyCmd"])
