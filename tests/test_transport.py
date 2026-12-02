import asyncio
import hashlib
import hmac
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

import pytest
from alibabacloud_credentials.client import Client as CredentialClient
from alibabacloud_credentials.models import Config

from agent_sandbox_sdk import _version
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


def test_target_repeated_states_and_tags_signed_together(listener, monkeypatch):
    monkeypatch.setattr(_version, "TARGET_API", True)
    endpoint, replies, captures = listener
    replies.append((200, {}, b'{"sandboxes":[]}'))
    invoke(Transport(endpoint, credential()), "listSandboxesV2",
           path={"teamID": "team/a"}, query={
               "state": ["running", "paused"], "templateID": "a b",
               "resourceTags": [{"key": "k", "value": "空格"}],
           })
    _, path, _, body = captures[0]
    assert urlsplit(path).path == "/pop/2026-08-20/teams/team%2Fa/sandboxes"
    assert parse_qs(urlsplit(path).query) == {
        "state": ["running", "paused"], "templateID": ["a b"],
        "resourceTags": ['[{"key":"k","value":"空格"}]'],
    }
    assert body == b""
    check_signature(captures[0])


def test_distinct_empty_bodies_and_no_automatic_redirect(listener):
    endpoint, replies, captures = listener
    transport = Transport(endpoint, credential())
    replies.extend([
        (307, {"Location": endpoint + "/second-service"}, b""),
        (200, {}, b"null"),
        (202, {}, b'{"requestId":"accepted"}'),
    ])
    first = invoke(transport, "UpdateApiKey", path={"apiKeyID": "a"})
    second = invoke(transport, "UpdateApiKey", path={"apiKeyID": "a"}, body={})
    third = invoke(transport, "DeleteWarmPool", path={"teamID": "t", "templateID": "b"})
    assert first[0] == 307 and first[2] is UNSET
    assert second[2] is None
    assert third[0] == 202 and third[2] == {"requestId": "accepted"}
    assert [c[3] for c in captures] == [b"", b"{}", b""]
    for request in captures:
        check_signature(request)


def test_preview_rejects_incompatible_operations_before_authorizing_or_sending(listener, monkeypatch):
    monkeypatch.setattr(_version, "TARGET_API", False)
    endpoint, _, captures = listener
    # This object cannot sign; a credential lookup here would fail the test.
    transport = Transport(endpoint, object())
    for operation in ("createSandbox", "listSandboxesV2", "getSandboxV2", "deleteSandbox",
                      "updateSandbox", "pauseSandbox", "connectSandbox", "allocateSandboxL4Endpoint",
                      "createTemplateV2", "listTemplatesV2", "deleteTemplateV2", "getTemplateV2",
                      "updateTemplateV2"):
        with pytest.raises(PreviewUnsupportedError) as error:
            invoke(transport, operation)
        assert error.value.operation_id == operation and error.value.reason
    assert not captures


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
