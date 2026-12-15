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

from agent_sandbox_sdk import AgentSandbox, CloudApiError
from agent_sandbox_sdk._common import UNSET
from agent_sandbox_sdk._transport import Transport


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


@pytest.mark.parametrize("asynchronous", [False, True])
@pytest.mark.parametrize("token", [None, "test-session-value"])
def test_explicit_credential_signs_snapshot_list(listener, monkeypatch, asynchronous, token):
    endpoint, replies, calls = listener
    monkeypatch.setenv("ALIBABA_CLOUD_ACCESS_KEY_ID", "other-id")
    monkeypatch.setenv("ALIBABA_CLOUD_ACCESS_KEY_SECRET", "other-secret")
    monkeypatch.setenv("ALIBABA_CLOUD_SECURITY_TOKEN", "other-token")
    cred = CredentialClient(Config(
        type="sts" if token else "access_key", access_key_id="TEST_ID",
        access_key_secret="test-signature-key", security_token=token,
    ))
    client = AgentSandbox(
        endpoint=endpoint, credential=cred,
    )
    replies.append((200, {"x-acs-request-id": "snapshot-list"}, b'{"snapshots":[]}'))
    snapshots = client.AsyncSnapshot if asynchronous else client.Snapshot
    page = snapshots.list(team_id="t")
    assert (asyncio.run(page.next_items()) if asynchronous else page.next_items()) == []
    assert page.last_result.api_metadata.request_id == "snapshot-list"
    (call,) = calls
    headers = call[2]
    assert headers["x-acs-action"] == "ListSnapshots"
    assert "Credential=TEST_ID," in headers["Authorization"]
    assert headers.get("x-acs-security-token") == token
    assert "X-API-Key" not in headers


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
        transport, "UpdateApiKey", path={"teamId": "t", "apiKeyId": "key/+ ?"}, body={"allowedVpcs": None},
        headers={"x-test": "accepted"}, use_async=use_async,
    )
    assert status == 429 and payload == {"code": "Busy"}
    assert headers["retry-after"] == "5" and headers["x-acs-request-id"] == "req"
    assert len(captures) == 1
    method, path, headers, body = captures[0]
    assert (method, path) == ("PATCH", "/pop/2026-12-15/teams/t/apiKeys/key%2F%2B%20%3F")
    assert headers["x-acs-action"] == "UpdateApiKey" and headers["x-acs-version"] == "2026-12-15"
    assert headers["x-acs-security-token"] == "test-session-value"
    assert body == b'{"allowedVpcs":null}'
    check_signature(captures[0])


@pytest.mark.parametrize("use_async", [False, True])
def test_snapshot_native_route_and_json_queries(listener, use_async):
    endpoint, replies, captures = listener
    replies.append((200, {}, b'{"snapshots":[]}'))
    result = invoke(Transport(endpoint, credential()), "ListSnapshots", path={"teamId": "t"}, query={
        "resourceTags": [{"tagKey": "project", "tagValue": "a+b c"}], "maxResults": 5,
    }, use_async=use_async)
    assert result[2] == {"snapshots": []}
    _, path, _, body = captures[0]
    assert urlsplit(path).path == "/pop/2026-12-15/teams/t/snapshots" and body == b""
    query = parse_qs(urlsplit(path).query)
    assert json.loads(query["resourceTags"][0]) == [{"tagKey": "project", "tagValue": "a+b c"}]
    assert query["maxResults"] == ["5"]
    check_signature(captures[0])


def test_target_repeated_states_and_tags_signed_together(listener):
    endpoint, replies, captures = listener
    replies.append((200, {}, b'{"sandboxes":[]}'))
    invoke(Transport(endpoint, credential()), "ListSandboxes",
           path={"teamId": "team/a"}, query={
               "state": ["running", "paused"], "templateId": "a b",
               "resourceTags": [{"tagKey": "k", "tagValue": "空格"}],
           })
    _, path, _, body = captures[0]
    assert urlsplit(path).path == "/pop/2026-12-15/teams/team%2Fa/sandboxes"
    assert parse_qs(urlsplit(path).query) == {
        "state": ["running", "paused"], "templateId": ["a b"],
        "resourceTags": ['[{"tagKey":"k","tagValue":"空格"}]'],
    }
    assert body == b""
    check_signature(captures[0])


def test_distinct_empty_bodies_and_no_automatic_redirect(listener):
    endpoint, replies, captures = listener
    transport = Transport(endpoint, credential())
    replies.extend([
        (307, {"Location": endpoint + "/second-service"}, b""),
        (200, {}, b"null"),
        (200, {}, b'{"requestId":"deleted"}'),
    ])
    first = invoke(transport, "UpdateApiKey", path={"teamId": "t", "apiKeyId": "a"})
    second = invoke(transport, "UpdateApiKey", path={"teamId": "t", "apiKeyId": "a"}, body={})
    third = invoke(transport, "DeleteTemplate", path={"teamId": "t", "templateId": "b"})
    assert first[0] == 307 and first[2] is UNSET
    assert second[2] is None
    assert third[0] == 200 and third[2] == {"requestId": "deleted"}
    assert [c[3] for c in captures] == [b"", b"{}", b""]
    for request in captures:
        check_signature(request)


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_public_key_update_preserves_each_source_representation_over_http(listener, use_async):
    endpoint, replies, captures = listener
    client = AgentSandbox(endpoint=endpoint, credential=credential())
    resource = client.AsyncApiKey if use_async else client.ApiKey
    cases = [
        ({}, None),
        ({"allowed_vpcs": None}, {"allowedVpcs": None}),
        ({"ip_whitelist": None, "ip_blacklist": None}, {"ipWhitelist": None, "ipBlacklist": None}),
        ({"ip_blacklist": []}, {"ipBlacklist": []}),
        ({"allowed_vpcs": []}, {"allowedVpcs": []}),
        ({"ip_whitelist": [], "ip_blacklist": [], "allowed_vpcs": []},
         {"ipWhitelist": [], "ipBlacklist": [], "allowedVpcs": []}),
    ]
    success = b'{"code":"OK","message":"ok","requestId":"r","apiKey":{"apiKeyId":"k"}}'
    for fields, expected in cases:
        replies.append((200, {}, success))
        call = resource.update("k", team_id="t", **fields)
        result = asyncio.run(call) if use_async else call
        assert result.api_key.api_key_id == "k"
        verb, route, headers, content = captures[-1]
        assert (verb, route) == ("PATCH", "/pop/2026-12-15/teams/t/apiKeys/k")
        if expected is None:
            assert content == b"" and "content-type" not in headers
        else:
            assert json.loads(content) == expected and headers.get_content_type() == "application/json"
        check_signature(captures[-1])
    assert len(captures) == len(cases)


def test_nullable_cursor_is_omitted_from_signed_query(listener):
    endpoint, replies, captures = listener
    replies.append((200, {}, b'{"teams":[]}'))
    invoke(Transport(endpoint, credential()), "ListTeams", query={"nextToken": None, "maxResults": 1})
    assert urlsplit(captures[0][1]).query == "maxResults=1"
    check_signature(captures[0])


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


@pytest.mark.parametrize("async_mode", [False, True])
def test_stats_sandbox_plan_on_wire(listener, async_mode):
    origin, replies, calls = listener
    sdk = AgentSandbox(endpoint=origin, credential=credential())
    metrics = sdk.AsyncMetrics if async_mode else sdk.Metrics
    usage = sdk.AsyncResourceUsage if async_mode else sdk.ResourceUsage
    base = {"start_time": "2026-12-01T00:00:00Z", "end_time": "2026-12-01T01:00:00Z"}
    for resource, required in ((metrics, {"metric_names": ["cpuUsedCores"], "period": 60}),
                               (usage, {"usage_names": ["vCpuSeconds"], "granularity": "Hour", **base})):
        for kwargs, expected in (({}, None), ({"sandbox_plan": "eco"}, "eco"), ({"sandbox_plan": "future"}, "future")):
            replies.append((403, {"X-Acs-Request-Id": "stats-id"}, b'{"code":"Forbidden"}'))
            with pytest.raises(CloudApiError) as error:
                result = resource.get_info(**required, **kwargs)
                if async_mode:
                    asyncio.run(result)
            values = parse_qs(urlsplit(calls[-1][1]).query)
            assert values.get("sandboxPlan") == ([expected] if expected is not None else None)
            assert "qos" not in values and error.value.request_id == "stats-id"
        before = len(calls)
        with pytest.raises(TypeError, match="qos"):
            result = resource.get_info(**required, qos="std", sandbox_plan="eco")
            if async_mode:
                asyncio.run(result)
        assert len(calls) == before


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize("resource,action,items,params", [
    ("Team", "ListTeams", "teams", {}),
    ("ApiKey", "ListApiKeys", "apiKeys", {"team_id": "t"}),
    ("Sandbox", "ListSandboxes", "sandboxes", {"team_id": "t"}),
    ("Template", "ListTemplates", "templates", {"team_id": "t"}),
    ("Snapshot", "ListSnapshots", "snapshots", {"team_id": "t"}),
    ("Volume", "ListVolumes", "volumes", {"team_id": "t"}),
    ("Quota", "ListQuota", "quotas", {}),
    ("CustomDomain", "ListCustomDomains", "customDomains", {}),
])
def test_null_cursor_is_an_absent_terminal_cursor(listener, use_async, resource, action, items, params):
    endpoint, replies, calls = listener
    payload = {"code": "200", "message": "ok", "requestId": "terminal", items: [], "nextToken": None, "maxResults": 10}
    replies.append((200, {}, json.dumps(payload).encode()))
    client = AgentSandbox(endpoint=endpoint, credential=credential())
    pages = getattr(client, ("Async" if use_async else "") + resource).list(**params)
    assert (asyncio.run(pages.next_items()) if use_async else pages.next_items()) == []
    assert not pages.has_next and pages.next_token is None
    assert pages.last_result.next_token is UNSET
    assert pages.last_metadata.request_id == "terminal"
    assert len(calls) == 1 and calls[0][2]["x-acs-action"] == action


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_domain_numeric_continuation_replaces_cursor_page_size(listener, use_async):
    endpoint, replies, calls = listener
    for number, domains in [(1, ["one.test", "two.test"]), (2, ["three.test"])]:
        payload = {"customDomains": [{"domainName": name} for name in domains],
                   "pageNumber": number, "pageSize": 2, "total": 3,
                   "nextToken": None, "hasMore": number == 1}
        replies.append((200, {"x-acs-request-id": f"domain-{number}"}, json.dumps(payload).encode()))
    client = AgentSandbox(endpoint=endpoint, credential=credential())
    resource = client.AsyncCustomDomain if use_async else client.CustomDomain
    pages = resource.list(max_results=10, next_token="initial")
    def read():
        return asyncio.run(pages.next_items()) if use_async else pages.next_items()
    assert [row.domain_name for row in read()] == ["one.test", "two.test"]
    assert pages.has_next and pages.last_metadata.request_id == "domain-1"
    assert [row.domain_name for row in read()] == ["three.test"]
    assert not pages.has_next and pages.last_metadata.request_id == "domain-2"
    assert [parse_qs(urlsplit(call[1]).query) for call in calls] == [
        {"maxResults": ["10"], "nextToken": ["initial"]},
        {"pageNumber": ["2"], "pageSize": ["2"]},
    ]
    assert pages.query["max_results"] == 10 and pages.query["next_token"] == "initial"


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize("template_type,options,expected", [
    ("default", {"qos": None}, {"qos": None}),
    ("default", {"runtime_config": None}, {"runtimeConfig": None}),
    ("default", {"qos": "future-plan"}, {"qos": "future-plan"}),
    ("layer", {"qos": "future-plan"}, {"qos": "future-plan"}),
    ("layer", {"runtime_config": {"cpu": 0.5}}, {"runtimeConfig": {"cpu": 0.5}}),
])
def test_template_creation_business_combinations_reach_service(listener, use_async, template_type, options, expected):
    endpoint, replies, calls = listener
    replies.append((400, {"x-acs-request-id": "template-service"},
                    b'{"code":"InvalidParameter","message":"service decision"}'))
    client = AgentSandbox(endpoint=endpoint, credential=credential())
    resource = client.AsyncTemplate if use_async else client.Template
    with pytest.raises(CloudApiError) as caught:
        result = resource.create(name="demo", team_id="t", template_type=template_type,
                                 build_config={"image": "example.test/base"}, **options)
        if use_async:
            asyncio.run(result)
    assert (caught.value.status_code, caught.value.code, caught.value.request_id) == (400, "InvalidParameter", "template-service")
    assert len(calls) == 1
    assert json.loads(calls[0][3]) == {
        "name": "demo", "templateType": template_type,
        "buildConfig": {"image": "example.test/base"}, **expected,
    }
