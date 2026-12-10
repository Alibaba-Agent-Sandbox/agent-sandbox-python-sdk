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
            for key, value in headers.items():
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
