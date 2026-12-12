import asyncio
import hashlib
import hmac
import json
import logging
import traceback
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit
from types import SimpleNamespace

import pytest
from alibabacloud_credentials.client import Client as CredentialClient
from alibabacloud_credentials.models import Config
from alibabacloud_credentials.exceptions import CredentialException
from Tea.core import TeaCore

from agent_sandbox_sdk import AgentSandbox, CloudApiError, CloudResponseContractError, PaginationContractError
from agent_sandbox_sdk._common import UNSET
from agent_sandbox_sdk._transport import PreviewUnsupportedError, Transport


@pytest.fixture
def listener():
    captures = []
    replies = []

    class Handler(BaseHTTPRequestHandler):
        def dispatch(self):
            body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            captures.append((self.command, self.path, self.headers, body))
            status, headers, payload = replies.pop(0)
            self.send_response(status)
            for key, value in (headers.items() if isinstance(headers, dict) else headers):
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(payload)

        do_GET = do_POST = do_PATCH = do_PUT = do_DELETE = dispatch

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}", replies, captures
        finally:
            server.shutdown()
            thread.join()


def credential():
    return CredentialClient(Config(
        type="sts", access_key_id="TEST_ID", access_key_secret="test-signature-key",
        security_token="test-session-value",
    ))


def check_signature(captured):
    method, path, headers, body = captured
    url = urlsplit(path)
    authorization = headers["Authorization"]
    algorithm, fields = authorization.split(" ", 1)
    parts = dict(field.split("=", 1) for field in fields.split(","))
    assert algorithm == "ACS3-HMAC-SHA256"
    assert parts["Credential"] == "TEST_ID"
    names = parts["SignedHeaders"].split(";")
    assert set(names) >= {"host", "x-acs-action", "x-acs-content-sha256", "x-acs-security-token"}
    canonical_headers = "".join(f"{name}:{headers[name].strip()}\n" for name in names)
    digest = hashlib.sha256(body).hexdigest()
    assert headers["x-acs-content-sha256"] == digest
    canonical = "\n".join([method, url.path, url.query, canonical_headers, parts["SignedHeaders"], digest])
    signing_string = f"{algorithm}\n{hashlib.sha256(canonical.encode()).hexdigest()}"
    signature = hmac.new(b"test-signature-key", signing_string.encode(), hashlib.sha256).hexdigest()
    assert signature == parts["Signature"]


def invoke(transport, operation, *, path=None, query=None, body=UNSET, headers=None, use_async=False):
    options = dict(path=path or {}, query=query or {}, body=body, headers=headers or {}, request_timeout=2)
    if use_async:
        return asyncio.run(transport.request_async(operation, **options))
    return transport.request(operation, **options)


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize("physical", [False, True])
@pytest.mark.parametrize("accepted", [False, True])
def test_layer_update_returns_native_write_receipt(listener, use_async, physical, accepted):
    endpoint, replies, calls = listener
    client = AgentSandbox(endpoint=endpoint, credential=credential())
    templates = client.AsyncTemplate if use_async else client.Template
    if not physical:
        replies.append((200, {"x-acs-request-id": "detail"}, b'{"templateID":"tpl","teamID":"team","templateType":"layer"}'))
    if accepted:
        replies.append((200, {"x-acs-request-id": "layer-write"}, b'{"templateID":"tpl"}'))
    else:
        replies.append((403, {"x-acs-request-id": "layer-write"}, b'{"Code":"Forbidden","Message":"denied"}'))

    def update():
        result = templates.update("tpl", team_id="team", physical_only=physical, runtime_config={"memory_size": 3072})
        return asyncio.run(result) if use_async else result

    if accepted:
        result = update()
        assert result.template.template_id == "tpl" and result.api_metadata.request_id == "layer-write"
    else:
        with pytest.raises(CloudApiError) as caught:
            update()
        assert (caught.value.status_code, caught.value.code, caught.value.request_id) == (403, "Forbidden", "layer-write")
    assert [call[0] for call in calls] == ([] if physical else ["GET"]) + ["PUT"]
    assert urlsplit(calls[-1][1]).path == "/pop/2026-08-20/templates/tpl"
    assert json.loads(calls[-1][3]) == {"runtimeConfig": {"memorySize": 3072}}


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_template_prefix_and_native_cursors_reach_signed_pop_requests(listener, use_async):
    endpoint, replies, captures = listener
    client = AgentSandbox(endpoint=endpoint, credential=credential())
    resource = client.AsyncTemplate if use_async else client.Template
    prefix = "Ab+c_%"
    pages = resource.list(team_id="t", prefix=prefix, max_results=1)
    native_cursor = "next:+/=&"

    def read():
        return asyncio.run(pages.next_items()) if use_async else pages.next_items()

    for expected_prefix, sent_cursor, returned_cursor in (
        (prefix, None, native_cursor), (prefix, native_cursor, None),
        ("abx_" + prefix, None, native_cursor), ("abx_" + prefix, native_cursor, native_cursor),
    ):
        payload = {"templates": [], **({"nextToken": returned_cursor} if returned_cursor else {})}
        replies.append((200, {"Content-Type": "application/json", "x-acs-request-id":"cursor-page"}, json.dumps(payload).encode()))
        if sent_cursor and sent_cursor == returned_cursor:
            with pytest.raises(PaginationContractError, match="cursor") as failure:
                read()
            assert not pages.has_next and pages.pagination_error is failure.value
            assert pages.last_metadata.request_id == failure.value.request_id == "cursor-page"
        else:
            assert pages.has_next and read() == []
        method, path, headers, body = captures[-1]
        assert method == "GET" and headers["x-acs-action"] == "ListTemplates" and not body
        assert parse_qs(urlsplit(path).query) == {
            "teamID": ["t"], "maxResults": ["1"], "prefix": [expected_prefix],
            **({"nextToken": [sent_cursor]} if sent_cursor else {}),
        }
        check_signature(captures[-1])
    assert len(captures) == 4


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize("filters", [{}, {"prefix": ""}], ids=["omitted", "empty"])
def test_unfiltered_template_list_keeps_native_pagination(listener, use_async, filters):
    endpoint, replies, captures = listener
    client = AgentSandbox(endpoint=endpoint, credential=credential())
    resource = client.AsyncTemplate if use_async else client.Template
    pages = resource.list(team_id="t", next_token="raw-token", **filters)
    replies.append((200, {}, b'{"templates": []}'))
    assert (asyncio.run(pages.next_items()) if use_async else pages.next_items()) == []
    assert not pages.has_next
    query = parse_qs(urlsplit(captures[0][1]).query, keep_blank_values=True)
    assert query == {"teamID": ["t"], "nextToken": ["raw-token"],
                     **{key: [value] for key, value in filters.items()}}
    check_signature(captures[0])


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_template_enterprise_registry_preserves_explicit_id(listener, use_async):
    endpoint, replies, calls = listener
    client = AgentSandbox(endpoint=endpoint, credential=credential())
    templates = client.AsyncTemplate if use_async else client.Template
    for owner in ("", "  "):
        replies.append((400, {"X-Acs-Request-Id": "registry-failure"}, b'{"Code":"InvalidParameter"}'))
        with pytest.raises(CloudApiError) as rejected:
            call = templates.create("example", build_config={"registry_type": "acree", "acr_instance_id": owner})
            if use_async:
                asyncio.run(call)
        assert rejected.value.request_id == "registry-failure" and rejected.value.status_code == 400
        assert json.loads(calls[-1][3])["runtimeConfig"]["sandboxConfig"] == {
            "registryType": "acree", "acrInstanceId": owner, "generation": 2,
        }
        check_signature(calls[-1])


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_layer_creation_lets_the_service_select_the_default_team(listener, use_async):
    endpoint, replies, calls = listener
    client = AgentSandbox(endpoint=endpoint, credential=credential())
    templates = client.AsyncTemplate if use_async else client.Template
    replies.extend([
        (403, {"X-Acs-Request-Id": "layer-denied"}, b'{"Code":"Forbidden"}'),
        (200, {"X-Acs-Request-Id": "layer-created"}, b'{"templateID":"actual-template"}'),
    ])

    def create():
        call = templates.create("library", template_type="layer", build_config={"image": "registry/library"})
        return asyncio.run(call) if use_async else call

    with pytest.raises(CloudApiError) as rejected:
        create()
    assert (rejected.value.status_code, rejected.value.request_id) == (403, "layer-denied")
    result = create()
    assert result.template.template_id == "actual-template" and result.template.team_id is UNSET
    assert result.api_metadata.request_id == "layer-created" and len(calls) == 2
    for captured in calls:
        assert captured[0] == "POST" and not urlsplit(captured[1]).query
        assert json.loads(captured[3]) == {
            "name": "library", "templateType": "layer", "runtimeConfig": {"sandboxConfig": {"image": "registry/library"}},
        }
        check_signature(captured)


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize("action", ["create", "update"])
def test_single_template_runtime_sizes_use_production_numeric_types(listener, use_async, action):
    endpoint, replies, calls = listener
    client = AgentSandbox(endpoint=endpoint, credential=credential())
    templates = client.AsyncTemplate if use_async else client.Template

    def submit(runtime):
        call = getattr(templates, action)("tpl", team_id="team", runtime_config=runtime)
        return asyncio.run(call) if use_async else call

    for field, wire, value in (("cpu", "cpu", 0.1), ("cpu", "cpu", 2.5), ("cpu", "cpu", 16777217),
                               ("memory_size", "memorySize", 0), ("disk_size", "diskSize", -1)):
        if action == "update":
            replies.append((200, {}, b'{"templateID":"tpl","teamID":"team","name":"ordinary"}'))
        replies.append((400, {"X-Acs-Request-Id": "runtime-write"}, b'{"Code":"InvalidParameter"}'))
        with pytest.raises(CloudApiError) as rejected:
            submit({field: value})
        assert rejected.value.status_code == 400 and rejected.value.request_id == "runtime-write"
        body = json.loads(calls[-1][3])["runtimeConfig"]
        assert body == {wire: value, **({"sandboxConfig": {"generation": 2}} if action == "create" else {})}
        check_signature(calls[-1])

    count = len(calls)
    for invalid in ({"cpu": 2**128}, {"memory_size": -(2**31) - 1}, {"disk_size": 2**31}):
        with pytest.raises(ValueError):
            submit(invalid)
    if action == "create":
        for sizes in ({"cpu": 0.1, "memory_size": 2048}, {"cpu": 2, "memory_size": 0}):
            with pytest.raises(ValueError):
                submit(sizes)
    assert len(calls) == count


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_gateway_receives_auto_resume_and_returns_its_own_error(listener, use_async):
    endpoint, replies, calls = listener
    client = AgentSandbox(endpoint=endpoint, sandbox_endpoint=endpoint, api_key="fixture", api_key_team_id="team")
    sandboxes = client.AsyncSandbox if use_async else client.Sandbox

    for mode, options, expected in (("omitted", {}, {}), ("kill", {"on_timeout": "kill"}, {"autoPause": False})):
        request_id = f"resume-{mode}"
        replies.append((400, {"X-Request-Id": request_id}, b'{"message":"Auto-resume requires auto-pause"}'))
        with pytest.raises(CloudApiError) as rejected:
            call = sandboxes.create("base", team_id="team", auto_resume=True, **options)
            if use_async:
                asyncio.run(call)
        assert (rejected.value.status_code, rejected.value.request_id) == (400, request_id)
        method, path, headers, body = calls[-1]
        assert (method, path, headers["x-api-key"]) == ("POST", "/sandboxes", "fixture")
        assert "Authorization" not in headers
        assert json.loads(body) == {"templateID": "base", "secure": True, "autoResume": {"enabled": True}, **expected}
    assert len(calls) == 2


@pytest.mark.parametrize("use_async", [False, True])
def test_signed_native_request_preserves_path_body_and_service_error(listener, use_async):
    endpoint, replies, captures = listener
    replies.append((429, {"Retry-After": "5", "x-acs-request-id": "req"}, b'{"code":"Busy"}'))
    transport = Transport(endpoint, credential())
    status, headers, payload = invoke(
        transport, "UpdateApiKey", path={"apiKeyID": "key/+ ?"}, body={"vpcBindings": None},
        headers={"x-test": "accepted"}, use_async=use_async,
    )
    assert status == 429 and payload == {"code": "Busy"}
    assert headers["retry-after"] == "5" and headers["x-acs-request-id"] == "req"
    assert len(captures) == 1
    method, path, headers, body = captures[0]
    assert (method, path) == ("PUT", "/pop/2026-08-20/api-keys/key%2F%2B%20%3F")
    assert headers["x-acs-action"] == "UpdateApiKey" and headers["x-acs-version"] == "2026-08-20"
    assert headers["x-acs-security-token"] == "test-session-value"
    assert body == b'{"vpcBindings":null}'
    check_signature(captures[0])


@pytest.mark.parametrize("use_async", [False, True])
def test_snapshot_native_route_and_json_queries(listener, use_async):
    endpoint, replies, captures = listener
    replies.append((200, {}, b'{"snapshots":[]}'))
    result = invoke(Transport(endpoint, credential()), "ListSnapshots", query={
        "resourceTags": [{"key": "project", "value": "a+b c"}], "maxResults": 5,
    }, use_async=use_async)
    assert result[2] == {"snapshots": []}
    _, path, _, body = captures[0]
    assert urlsplit(path).path == "/pop/2026-08-20/snapshots" and body == b""
    query = parse_qs(urlsplit(path).query)
    assert json.loads(query["resourceTags"][0]) == [{"key": "project", "value": "a+b c"}]
    assert query["maxResults"] == ["5"]
    check_signature(captures[0])


def test_distinct_empty_bodies_and_no_automatic_redirect(listener):
    endpoint, replies, captures = listener
    transport = Transport(endpoint, credential())
    replies.extend([
        (307, {"Location": endpoint + "/second-service"}, b""),
        (200, {}, b"null"),
        (200, {}, b'{"requestId":"completed"}'),
    ])
    first = invoke(transport, "UpdateApiKey", path={"apiKeyID": "a"})
    second = invoke(transport, "UpdateApiKey", path={"apiKeyID": "a"}, body={})
    third = invoke(transport, "DeleteTeam", path={"teamID": "t"})
    assert first[0] == 307 and first[2] is UNSET
    assert second[2] is None
    assert third[0] == 200 and third[2] == {"requestId": "completed"}
    assert [c[3] for c in captures] == [b"", b"{}", b""]
    for request in captures:
        check_signature(request)


@pytest.mark.parametrize("endpoint", [
    "http://sandbox.example", "https://user:password@example.com", "https://endpoint.example/wrong",
    "https://endpoint.example?query=1", "https://endpoint.example#frag",
])
def test_rejects_ambiguous_or_plaintext_service_endpoint(endpoint):
    with pytest.raises(ValueError):
        Transport(endpoint, credential())


@pytest.mark.parametrize("header", ["HOST", "X-AcS-Security-Token", "Authorization", "x-access-token"])
def test_additional_headers_cannot_replace_routing_or_authentication(listener, header):
    endpoint, _, captures = listener
    with pytest.raises(ValueError):
        invoke(Transport(endpoint, credential()), "CreateTeam", headers={header: "fake"})
    assert not captures


def test_invalid_endpoint_and_header_diagnostics_do_not_echo_secret(listener):
    with pytest.raises(ValueError) as exc:
        Transport("https://service.invalid:secret-value", object())
    assert "secret-value" not in str(exc.value)
    endpoint, _, captures = listener
    with pytest.raises(ValueError) as exc:
        invoke(Transport(endpoint, object()), "CreateTeam", headers={"x-trace": "secret-value\r\n"})
    assert "secret-value" not in str(exc.value)
    assert not captures


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_uri_credential_failure_protects_diagnostics(listener, caplog, capfd, monkeypatch, use_async):
    endpoint, _, captures = listener
    marker = "fixture-private-value"
    provider = CredentialClient(Config(type="credentials_uri", credentials_uri=endpoint + "/credentials?label=" + marker))
    requests = []

    def reject(request, options):
        requests.append((request.pathname, request.query))
        return SimpleNamespace(status_code=403, body=json.dumps({"reason": marker}).encode())

    async def reject_async(request, options):
        return reject(request, options)

    # Run the actual URI provider and its refresh logger with a deterministic
    # credential-service response. The separate POP endpoint must receive nothing.
    monkeypatch.setattr(TeaCore, "do_action", reject)
    monkeypatch.setattr(TeaCore, "async_do_action", reject_async)
    pop = AgentSandbox(endpoint=endpoint, sandbox_endpoint=endpoint, credential=provider)
    with pytest.raises(CredentialException) as failure:
        if use_async:
            asyncio.run(pop.AsyncSandbox.get_info("owned", team_id="team"))
        else:
            pop.Sandbox.get_info("owned", team_id="team")
    err = failure.value
    assert marker in str(err.provider_error)
    assert err.__cause__ is None
    assert marker not in str(err) and marker not in "".join(traceback.format_exception(err))
    assert marker not in caplog.text and marker not in capfd.readouterr().err
    assert requests == [("/credentials", {"label": marker})] and not captures
    logging.getLogger("credentials").warning("other credential caller")
    assert "other credential caller" in caplog.text


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_native_sandbox_name_and_tag_requests_are_signed_and_scoped(listener, use_async):
    endpoint, replies, captured = listener
    cloud = AgentSandbox(endpoint=endpoint, credential=credential())
    sandbox = cloud.AsyncSandbox if use_async else cloud.Sandbox

    def reply(status, request_id, body):
        replies.append((status, {"x-acs-request-id": request_id}, json.dumps(body).encode()))

    def take(pager):
        fetched = pager.next_items()
        return asyncio.run(fetched) if use_async else fetched

    tags = [{"tag_key": "purpose", "tag_value": "qa"}]
    item = {"sandboxID": "i", "teamID": "t", "templateID": "old", "templateName": "demo",
            "state": "terminated", "memorySize": 256, "teamName": "test",
            "resourceTags": [{"tagKey": "purpose", "tagValue": "qa"}]}
    reply(200, "s-1", {"code": 200, "sandboxes": [item], "maxResults": 2, "nextToken": "s-next"})
    reply(200, "s-2", {"sandboxes": [], "maxResults": 2, "nextToken": ""})
    start = "2026-12-10T00:00:00.123+08:00"
    named = sandbox.list(team_id="t", template_name="demo", state=["running", "terminated"],
                         resource_tags=tags, max_results=2, order="desc", started_after=start)
    assert not captured and named.query["template_name"] == "demo" and named.limit == 2
    row, = take(named)
    assert named.last_result.code == "200" and named.last_metadata.envelope_fields["code"] == 200
    assert (row.memory_size, row.template_id, row.template_name, row.resource_tags[0].tag_key) == (256, "old", "demo", "purpose")
    assert row.extra_fields["teamName"] == "test"
    assert named.next_token == "s-next" and take(named) == [] and named.last_metadata.request_id == "s-2"
    for verb, path, headers, body in captured:
        url = urlsplit(path)
        query = parse_qs(url.query)
        assert verb == "GET" and url.path == "/pop/2026-08-20/sandboxes" and not body
        assert headers["x-acs-action"] == "ListSandboxes" and headers["x-acs-version"] == "2026-08-20"
        assert headers["Authorization"].startswith("ACS3-HMAC-SHA256") and headers.get("x-api-key") is None
        assert query["teamID"] == ["t"] and query["templateName"] == ["demo"] and query["state"] == ["running,terminated"]
        assert query["order"] == ["desc"] and query["startedAfter"] == [start]
        assert json.loads(query["resourceTags"][0]) == [{"key": "purpose", "value": "qa"}]
    assert named.last_result.next_token == ""
    assert len(captured) == 2 and parse_qs(urlsplit(captured[-1][1]).query)["nextToken"] == ["s-next"]
    reply(200, "tags", {"sandboxes": []})
    tagged = sandbox.list(team_id="t", resource_tags=tags, metadata={})
    assert take(tagged) == [] and tagged.last_metadata.request_id == "tags"
    assert parse_qs(urlsplit(captured[-1][1]).query)["state"] == ["running,paused"]
    # A RAM-only operation keeps the requested Team even when the client also has a Team key.
    independent = AgentSandbox(endpoint=endpoint, sandbox_endpoint=endpoint, credential=credential(),
                               api_key="other-team-value", api_key_team_id="other-team")
    reply(200, "ram-only", {"sandboxes": [item]})
    other = independent.AsyncSandbox if use_async else independent.Sandbox
    assert take(other.list(team_id="t", template_name="demo", state=["terminated"]))[0].team_id == "t"
    reply(200, "name-result", {"sandboxes": [], "nextToken": None})
    reply(403, "optional-read", {"code":"Forbidden", "message":"no template read"})
    missing = sandbox.list(team_id="t", template_name="missing")
    assert take(missing) == [] and missing.last_metadata.request_id == "name-result"
    assert missing.last_result.next_token is None and tagged.last_result.next_token is UNSET
    reply(200, "wrong-team", {"sandboxes": [{**item, "teamID": "foreign"}]})
    with pytest.raises(CloudResponseContractError, match="teamID") as cross_team:
        take(sandbox.list(team_id="t", template_name="demo", state=["terminated"]))
    assert cross_team.value.request_id == "wrong-team" and not replies


@pytest.mark.parametrize("async_mode", [False, True])
def test_team_key_catalog_and_snapshot_routes(listener, async_mode):
    origin, replies, calls = listener
    client = AgentSandbox(endpoint=origin, sandbox_endpoint=origin, api_key="test-key", api_key_team_id="team")
    client = client.with_options(api_headers={"X-Scope": "scoped"})
    template, volume, snapshot = ((client.AsyncTemplate, client.AsyncVolume, client.AsyncSnapshot)
                                  if async_mode else (client.Template, client.Volume, client.Snapshot))
    def take(value):
        return asyncio.run(value) if async_mode else value

    def reply(code, data, **headers):
        replies.append((code, {"X-Request-Id": "observed", **headers},
                        b"" if data is None else json.dumps(data).encode()))

    reply(200, [{"templateID": "tpl", "userDefined": [0, False]}], **{"X-Next-Token": "opaque/+"})
    page = take(template.list_available(team_id="team", limit=1, next_token="before/&"))
    assert page.items == [{"templateID": "tpl", "userDefined": [0, False]}]
    assert page.next_token == "opaque/+" and page.api_metadata.request_id == "observed"
    assert parse_qs(urlsplit(calls[-1][1]).query) == {"teamID": ["team"], "limit": ["1"], "nextToken": ["before/&"]}
    for options, query in (({}, {}), ({"limit": 0}, {"limit": ["0"]}), ({"limit": -1}, {"limit": ["-1"]})):
        reply(200, [])
        assert take(template.list_available(team_id="team", **options)).api_metadata.request_id == "observed"
        assert parse_qs(urlsplit(calls[-1][1]).query) == {"teamID": ["team"], **query}
    reply(200, [{"volumeID": "vol", "name": "src"}])
    assert take(volume.list_available(team_id="team")).items[0]["name"] == "src"

    sid = "56c52038-095e-4b0a-965b-cbddb99bf060"
    item = {"snapshotID": sid, "names": ["sandbox/snap"]}
    reply(201, item)
    result = take(snapshot.create("s1", team_id="team", name="snap"))
    assert calls[-1][1] == "/sandboxes/s1/snapshots" and json.loads(calls[-1][3]) == {"name": "snap"}
    assert result.snapshot.snapshot_id == sid and result.snapshot.names == item["names"]
    assert result.request_id == "observed" and result.snapshot.team_id is UNSET
    reply(200, [item], **{"X-Next-Token": "cursor"})
    pages = snapshot.list(sandbox_id="s1", name="snap", max_results=1)
    assert take(pages.next_items())[0].snapshot_id == sid and pages.next_token == "cursor"
    assert parse_qs(urlsplit(calls[-1][1]).query) == {"sandboxID": ["s1"], "name": ["snap"], "limit": ["1"]}
    before = len(calls)
    reply(404, {"code": "NotFound", "message": "unknown snapshot"})
    with pytest.raises(CloudApiError) as missing:
        take(snapshot.delete("missing-id", team_id="team"))
    assert missing.value.status_code == 404 and missing.value.request_id == "observed"
    reply(204, None)
    assert take(snapshot.delete(sid, team_id="team")).api_metadata.status_code == 204
    assert [(call[0], call[1]) for call in calls[before:]] == [
        ("DELETE", "/templates/missing-id"), ("DELETE", "/templates/" + sid)]
    before = len(calls)
    with pytest.raises(PreviewUnsupportedError):
        take(snapshot.create("s1", team_id="team", snapshot_retention=1))
    with pytest.raises(PreviewUnsupportedError):
        take(snapshot.list(resource_group_id="one").next_items())
    with pytest.raises(ValueError, match="team_id"):
        take(volume.list_available(team_id="another-team"))
    assert len(calls) == before
    assert all(h["X-API-Key"] == "test-key" and not h["Authorization"] and h["X-Scope"] == "scoped" for _, _, h, _ in calls)

    reply(403, {"message": "denied"})
    with pytest.raises(CloudApiError) as error:
        take(snapshot.delete(sid, team_id="team"))
    assert error.value.request_id == "observed" and calls[-1][0] == "DELETE"


@pytest.mark.parametrize("asynchronous", [False, True])
def test_sparse_volume_uses_service_error_and_repeated_public_headers(listener, asynchronous):
    origin, responses, calls = listener
    client = AgentSandbox(endpoint=origin, credential=credential())
    volume = client.AsyncVolume if asynchronous else client.Volume
    objects = (
        ({"oss_volume_config": {"read_only": False}}, {"ossVolumeConfig": {"readOnly": False}}),
        ({"oss_volume_config": {"bucket_name": ""}}, {"ossVolumeConfig": {"bucketName": ""}}),
        ({"agentic_fs_volume_config": {"user_id": 0}}, {"agenticFSVolumeConfig": {"userID": 0}}),
        ({"agentic_bucket_volume_config": {}}, {"agenticBucketVolumeConfig": {}}),
        ({"vpc_config": {"v_switch_ids": []}}, {"mountConfig": {"vpcConfig": {"vSwitchIds": []}}}),
    )
    headers = [("X-Acs-Request-Id", "req-id"), ("X-Trace", "first, part"), ("X-Trace", "second"),
               ("Set-Cookie", "private=fixture")]
    for arguments, expected in objects:
        for op in ("create", "update"):
            responses.append((400, headers, b'{"Code":"InvalidParameter","Message":"missing field"}'))
            with pytest.raises(CloudApiError) as failure:
                call = getattr(volume, op)("name-or-id", team_id="team", **arguments)
                if asynchronous:
                    asyncio.run(call)
            error = failure.value
            assert (error.code, error.message, error.request_id) == ("InvalidParameter", "missing field", "req-id")
            assert error.header_values["x-trace"] == ["first, part", "second"] and "set-cookie" not in error.header_values
            body = json.loads(calls[-1][3])
            assert all(body[k] == v for k, v in expected.items())


@pytest.mark.parametrize("asynchronous", [False, True])
def test_team_key_error_fields_and_fallback(listener, asynchronous):
    origin, replies, calls = listener
    client = AgentSandbox(endpoint=origin, sandbox_endpoint=origin, api_key="fixture", api_key_team_id="team")
    sandbox = client.AsyncSandbox if asynchronous else client.Sandbox
    for body in ({"Code": 9, "Message": "denied", "Details": {"a": 1}, "AccessDeniedDetail": "policy"}, {}):
        replies.append((403, {"X-Request-Id": "expected"}, json.dumps(body).encode()))
        with pytest.raises(CloudApiError) as failure:
            value = sandbox.get_info("sample", team_id="team")
            if asynchronous:
                asyncio.run(value)
        assert failure.value.request_id == "expected" and failure.value.message == body.get("Message", "Forbidden")
        if body:
            assert (failure.value.code, failure.value.details, failure.value.access_denied_detail) == (9, {"a": 1}, "policy")
