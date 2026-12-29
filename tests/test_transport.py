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
            if callable(payload):
                payload = payload()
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
        sandbox_endpoint=endpoint, api_key="fixture-team-key", api_key_team_id="t",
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


def incomplete_profile_row():
    return {"teamID": "t", "templateID": "physical", "name": "abx_owned_1_2048_d",
            "runtimeConfig": {"cpu": 1, "memorySize": 2048},
            "resourceTags": [{"tagKey": "abx-profile-set", "tagValue": "a" * 32}]}


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize("method", ["create", "connect", "get_info", "list"])
@pytest.mark.parametrize("returned", [
    {"templateName": None}, {"resourceTags": None},
    {"resourceTags": [{"tagKey": None, "tagValue": None, "tagType": "custom"}]},
])
def test_gateway_null_template_fields_are_preserved(listener, use_async, method, returned):
    endpoint, replies, calls = listener
    client = AgentSandbox(endpoint=endpoint, sandbox_endpoint=endpoint,
                          api_key="fixture-key", api_key_team_id="t")
    sandbox = client.AsyncSandbox if use_async else client.Sandbox
    row = {"sandboxID": "owned", "templateID": "physical", "state": "running",
           "domain": "example.test", "envdVersion": "0.6.1", "envdAccessToken": "fixture", **returned}
    replies.append((201 if method == "create" else 200, {"X-Request-Id": "nullable-fields"},
                    json.dumps([row] if method == "list" else row).encode()))
    if method == "list":
        result = sandbox.list(team_id="t").next_items()
    elif method == "create":
        result = sandbox.create("base", team_id="t")
    else:
        result = getattr(sandbox, method)("owned", team_id="t")
    if use_async:
        result = asyncio.run(result)
    info = result[0] if method == "list" else result.result.sandbox if method in ("create", "connect") else result
    if "templateName" in returned:
        assert info.template_name is None and info.resource_tags is UNSET
    elif returned["resourceTags"] is None:
        assert info.resource_tags is None and info.template_name is UNSET
    else:
        assert info.resource_tags[0].tag_key is None and info.resource_tags[0].tag_value is None
        assert info.resource_tags[0].extra_fields["tagType"] == "custom"
    assert info.api_metadata.request_id == "nullable-fields" and len(calls) == 1


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize("network,expected", [
    (UNSET, {}), ({}, {"network": {}}),
    ({"allow_internet_access": False}, {"allow_internet_access": False}),
])
def test_empty_oauth_does_not_add_network(listener, use_async, network, expected):
    endpoint, replies, calls = listener
    client = AgentSandbox(endpoint=endpoint, sandbox_endpoint=endpoint,
                          api_key="fixture-key", api_key_team_id="t")
    sandbox = client.AsyncSandbox if use_async else client.Sandbox
    replies.append((400, {"X-Request-Id": "identity-check"},
                    b'{"code":"IdentityRejected","message":"service decision"}'))
    with pytest.raises(CloudApiError) as failure:
        result = sandbox.create("base", team_id="t", network=network,
                                iam={"managed_identity": {"name": "identity", "oauth": {}}})
        if use_async:
            asyncio.run(result)
    assert json.loads(calls[0][3]) == {"templateID": "base", "secure": True,
                                      "metadata": {"fc.sandbox.identity.name": "identity"}, **expected}
    assert (failure.value.code, failure.value.request_id) == ("IdentityRejected", "identity-check")


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_omitted_build_name_is_not_logged_as_none(listener, use_async):
    endpoint, replies, calls = listener
    client = AgentSandbox(endpoint=endpoint, sandbox_endpoint=endpoint,
                          api_key="fixture-key", api_key_team_id="t")
    templates = client.AsyncTemplate if use_async else client.Template
    logs = []
    replies.append((400, {"X-Request-Id": "build-name"}, b'{"code":"NameRejected"}'))
    with pytest.raises(CloudApiError) as failure:
        result = templates.build_in_background(templates().from_image("sample"), team_id="t", on_build_logs=logs.append)
        if use_async:
            asyncio.run(result)
    assert json.loads(calls[0][3]) == {}
    assert any(entry.message == "Requesting build for template: " for entry in logs)
    assert failure.value.request_id == "build-name"


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_incomplete_profile_is_readable_by_id_after_listing(listener, use_async):
    endpoint, replies, calls = listener
    client = AgentSandbox(endpoint=endpoint, credential=credential())
    templates = client.AsyncTemplate if use_async else client.Template
    row = incomplete_profile_row()
    replies.extend([
        (200, {"x-acs-request-id": "list-physical"}, json.dumps({"templates": [row]}).encode()),
        (200, {"x-acs-request-id": "read-physical"}, json.dumps(row).encode()),
    ])
    page = templates.list(team_id="t")
    items = asyncio.run(page.next_items()) if use_async else page.next_items()
    result = templates.get_info(items[0].template_id, team_id="t")
    if use_async:
        result = asyncio.run(result)
    assert result.template.template_id == items[0].template_id == "physical"
    assert result.template.name == items[0].name == row["name"]
    assert result.template.profiles is UNSET
    assert result.api_metadata.request_id == "read-physical"
    assert [call[2]["x-acs-action"] for call in calls] == ["ListTemplates", "GetTemplate"]


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize("name", ["abx_owned_1_2048_d", "owned"])
def test_incomplete_profile_cannot_rewrite_requested_sandbox_name(listener, use_async, name):
    endpoint, replies, calls = listener
    client = AgentSandbox(endpoint=endpoint, credential=credential(), sandbox_endpoint=endpoint,
                          api_key="fixture-key", api_key_team_id="t")
    sandbox = client.AsyncSandbox if use_async else client.Sandbox
    row = {"teamID": "t", "templateID": "physical", "name": "abx_owned_1_2048_d",
           "resourceTags": [{"tagKey": "abx-profile-set", "tagValue": "a" * 32}]}
    matched = [] if name == row["name"] else [row]
    replies.extend([
        (404, {"X-Request-Id": "service-decision"}, b'{"code":"TemplateRejected","message":"not available"}'),
        (200, {"x-acs-request-id": "managed-name"}, json.dumps({"templates": matched}).encode()),
    ])
    with pytest.raises(CloudApiError) as caught:
        result = sandbox.create(team_id="t", template_name=name)
        if use_async:
            asyncio.run(result)
    assert (caught.value.status_code, caught.value.code, caught.value.request_id) == (404, "TemplateRejected", "service-decision")
    assert [call[0] for call in calls] == ["POST", "GET"]
    assert json.loads(calls[0][3]) == {"templateName": name, "secure": True}


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize("key_option", ["typed", "header"])
def test_keyed_create_cannot_fall_back_from_a_resolved_template_to_its_name(listener, use_async, key_option):
    endpoint, replies, calls = listener
    client = AgentSandbox(endpoint=endpoint, credential=credential(), sandbox_endpoint=endpoint,
                          api_key="fixture-key", api_key_team_id="t")
    sandbox = client.AsyncSandbox if use_async else client.Sandbox
    key = "template-replay-key"
    row = incomplete_profile_row()
    row["resourceTags"].append({"tagKey": "abx-profile-sizes", "tagValue": "1x2048"})
    resolved = (200, {}, json.dumps({"templates": [row]}).encode())
    empty = (200, {}, b'{"templates":[]}')
    denied = (403, {"X-Acs-Request-Id": "template-denied"}, b'{"Code":"Forbidden"}')
    not_found = (404, {"X-Request-Id": "gw-missing"}, b'{"code":"TemplateNotFound","message":"missing"}')
    created = (201, {}, b'{"sandboxID":"owned-sandbox","templateID":"physical",'
                       b'"domain":"example.test","envdVersion":"0.6.1","envdAccessToken":"fixture"}')

    def create(**options):
        request = sandbox.create(team_id="t", **options)
        return asyncio.run(request) if use_async else request

    def key_arguments(value):
        return {"idempotency_key": value} if key_option == "typed" else {"api_headers": {"IDEMPOTENCY-KEY": value}}

    keyed = key_arguments(key)
    replies.extend([resolved, created])
    created_sb = create(template_name="owned", **keyed)
    assert created_sb.sandbox_id == "owned-sandbox"
    assert (created_sb.result.sandbox.template_id, created_sb.result.sandbox.template_name) == ("physical", "owned")
    assert [call[0] for call in calls] == ["GET", "POST"]
    assert json.loads(calls[-1][3]) == {"templateID": "physical", "secure": True}
    assert calls[-1][2].get_all("Idempotency-Key") == [key]
    calls.clear()

    replies.extend([denied, created])
    with pytest.raises(CloudApiError) as rejected:
        create(template_name="owned", **keyed)
    assert (rejected.value.status_code, rejected.value.request_id) == (403, "template-denied")
    assert [call[0] for call in calls] == ["GET"]
    assert calls[0][2].get("Idempotency-Key") is None
    assert replies.pop() is created
    calls.clear()

    replies.extend([empty, created])
    assert create(template_name="owned", **keyed).sandbox_id == "owned-sandbox"
    assert [call[0] for call in calls] == ["GET", "POST"]
    assert json.loads(calls[-1][3]) == {"templateName": "owned", "secure": True}
    assert calls[-1][2].get_all("Idempotency-Key") == [key]
    calls.clear()

    replies.extend([created, not_found, denied, created, empty, created])
    create(template_name="owned")
    with pytest.raises(CloudApiError) as missing:
        create(template_name="owned")
    assert (missing.value.status_code, missing.value.request_id) == (404, "gw-missing")
    create(template_id="physical", **key_arguments("fixed-id-key"))
    create(template_name="owned:stable", **key_arguments("qualified-name-key"))
    assert [call[0] for call in calls] == ["POST", "POST", "GET", "POST", "GET", "POST"]
    assert json.loads(calls[0][3]) == {"templateName": "owned", "secure": True}
    assert json.loads(calls[1][3]) == {"templateName": "owned", "secure": True}
    assert json.loads(calls[3][3]) == {"templateID": "physical", "secure": True}
    assert json.loads(calls[5][3]) == {"templateName": "owned:stable", "secure": True}
    assert [call[2].get_all("Idempotency-Key") for call in calls] == [None, None, None, ["fixed-id-key"], None, ["qualified-name-key"]]
    assert not replies


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_sandbox_create_image_names_sparse_fallback_and_team_key_reuse(listener, use_async):
    endpoint, replies, calls = listener
    ram_only = AgentSandbox(endpoint=endpoint, credential=credential(), sandbox_endpoint=endpoint)
    sandbox = ram_only.AsyncSandbox if use_async else ram_only.Sandbox
    image = "swe-env-registry-vpc.cn-shanghai.cr.aliyuncs.com/test/ubuntu-debug-amd64-gys:v2.1"
    untagged = "swe-env-registry-vpc.cn-shanghai.cr.aliyuncs.com/test/ubuntu-debug-amd64-gys"

    def run(coro):
        return asyncio.run(coro) if use_async else coro

    key_list = (200, {}, b'{"code":"200","pageNumber":1,"pageSize":100,"total":1,"apiKeys":[{"apiKeyID":"k1","teamID":"t","status":"active"}]}')
    key_desc = (200, {}, b'{"code":"200","apiKey":{"apiKeyID":"k1","teamID":"t","status":"active","apiKeyValue":"ram-key","apiKeyMask":"ram-***"}}')
    gw_404 = (404, {"X-Request-Id": "gw-404"}, b'{"code":"TemplateNotFound","message":"not found"}')
    sparse_row = {
        "teamID": "t",
        "templateID": "tpl-img-default",
        "name": f"abx_{image}_2_2048_d",
        "resourceTags": [
            {"tagKey": "abx-profile-set", "tagValue": "b" * 32},
            {"tagKey": "abx-profile-sizes", "tagValue": "2x2048"},
        ],
    }
    full_row = {**sparse_row, "runtimeConfig": {"cpu": 2, "memorySize": 2048}}
    created_img = (201, {}, json.dumps({
        "sandboxID": "sb-img",
        "teamID": "t",
        "templateID": "tpl-img-default",
        "domain": "example.test",
        "envdVersion": "0.6.1",
        "envdAccessToken": "tok",
    }).encode())

    # 1. POP ListApiKeys 404 must NOT trigger ListTemplates fallback.
    replies.append((404, {"X-Acs-Request-Id": "key-404"}, b'{"code":"TeamNotFound","message":"no team"}'))
    with pytest.raises(CloudApiError) as key_err:
        run(sandbox.create(team_id="t", template_name=image))
    assert (key_err.value.status_code, key_err.value.code) == (404, "TeamNotFound")
    assert [c[2].get("x-acs-action") for c in calls] == ["ListApiKeys"]
    calls.clear()

    # 2. Direct untagged image launch succeeds in 1 POST /sandboxes after resolving Team key once (0 ListTemplates).
    replies.extend([key_list, key_desc, created_img])
    sb = run(sandbox.create(team_id="t", template_name=untagged, request_timeout=15))
    assert sb.sandbox_id == "sb-img"
    assert [c[2].get("x-acs-action") or c[0] for c in calls] == ["ListApiKeys", "DescribeApiKey", "POST"]
    assert json.loads(calls[-1][3]) == {"templateName": untagged, "secure": True}
    calls.clear()

    # 3. Unkeyed 404 on image-named managed template -> sparse ListTemplates -> GetTemplate -> 2nd POST reusing resolved Team key!
    replies.extend([
        key_list,
        key_desc,
        gw_404,
        (200, {}, json.dumps({"templates": [sparse_row]}).encode()),
        (200, {}, json.dumps(full_row).encode()),
        created_img,
    ])
    sb = run(sandbox.create(team_id="t", template_name=image, request_timeout=15))
    assert (sb.result.sandbox.template_id, sb.result.sandbox.template_name) == ("tpl-img-default", image)
    assert [c[2].get("x-acs-action") or c[0] for c in calls] == [
        "ListApiKeys", "DescribeApiKey", "POST", "ListTemplates", "GetTemplate", "POST",
    ]
    assert json.loads(calls[2][3]) == {"templateName": image, "secure": True}
    assert json.loads(calls[5][3]) == {"templateID": "tpl-img-default", "secure": True}
    assert calls[2][2]["X-API-Key"] == calls[5][2]["X-API-Key"] == "ram-key"
    calls.clear()

    # 4. Empty template_name="" with explicit cpu + memory_size fails locally with 0 HTTP calls.
    with pytest.raises(ValueError, match="template_name"):
        run(sandbox.create(team_id="t", template_name="", cpu=2, memory_size=2048))
    assert not calls


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize("method", ["update", "delete"])
def test_incomplete_profile_still_blocks_unconfirmed_group_write(listener, use_async, method):
    endpoint, replies, calls = listener
    client = AgentSandbox(endpoint=endpoint, credential=credential())
    templates = client.AsyncTemplate if use_async else client.Template
    replies.append((200, {"x-acs-request-id": "read-marker"}, json.dumps(incomplete_profile_row()).encode()))
    options = {"runtime_config": {"disk_size": 3072}} if method == "update" else {}
    with pytest.raises(CloudResponseContractError) as caught:
        result = getattr(templates, method)("physical", team_id="t", **options)
        if use_async:
            asyncio.run(result)
    assert caught.value.request_id == "read-marker"
    assert [call[0] for call in calls] == ["GET"]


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
@pytest.mark.parametrize("method", ["update", "delete"])
def test_template_write_stops_when_lookup_is_denied(listener, use_async, method):
    endpoint, replies, calls = listener
    client = AgentSandbox(endpoint=endpoint, credential=credential())
    templates = client.AsyncTemplate if use_async else client.Template
    replies.append((403, {"x-acs-request-id": "read-denied"}, b'{"Code":"Forbidden"}'))
    options = {"runtime_config": {"disk_size": 3072}} if method == "update" else {}
    with pytest.raises(CloudApiError) as caught:
        result = getattr(templates, method)("tpl", team_id="team", **options)
        if use_async:
            asyncio.run(result)
    assert (caught.value.status_code, caught.value.request_id) == (403, "read-denied")
    assert [call[0] for call in calls] == ["GET"]


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize("accepted", [False, True])
def test_layer_update_returns_native_write_receipt(listener, use_async, accepted):
    endpoint, replies, calls = listener
    client = AgentSandbox(endpoint=endpoint, credential=credential())
    templates = client.AsyncTemplate if use_async else client.Template
    replies.append((200, {"x-acs-request-id": "detail"}, b'{"templateID":"tpl","teamID":"team","templateType":"layer"}'))
    if accepted:
        replies.append((200, {"x-acs-request-id": "layer-write"}, b'{"templateID":"tpl"}'))
    else:
        replies.append((403, {"x-acs-request-id": "layer-write"}, b'{"Code":"Forbidden","Message":"denied"}'))

    def update():
        result = templates.update("tpl", team_id="team", runtime_config={"memory_size": 3072})
        return asyncio.run(result) if use_async else result

    if accepted:
        result = update()
        assert result.template.template_id == "tpl" and result.api_metadata.request_id == "layer-write"
    else:
        with pytest.raises(CloudApiError) as caught:
            update()
        assert (caught.value.status_code, caught.value.code, caught.value.request_id) == (403, "Forbidden", "layer-write")
    assert [call[0] for call in calls] == ["GET", "PUT"]
    assert urlsplit(calls[-1][1]).path == "/pop/2026-08-20/templates/tpl"
    assert json.loads(calls[-1][3]) == {"runtimeConfig": {"memorySize": 3072}}


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_numbered_list_omits_unspecified_page_and_uses_service_cursor(listener, use_async):
    endpoint, replies, calls = listener
    client = AgentSandbox(endpoint=endpoint, credential=credential())
    for resource, field in (("Team", "teams"), ("ApiKey", "apiKeys")):
        pages = getattr(client, ("Async" if use_async else "") + resource).list(max_results=1)
        for number in (1, 2):
            payload = {field: [], "pageNumber": number, "pageSize": 1, "total": 2}
            replies.append((200, {}, json.dumps(payload).encode()))
            assert (asyncio.run(pages.next_items()) if use_async else pages.next_items()) == []
            query = parse_qs(urlsplit(calls[-1][1]).query, keep_blank_values=True)
            assert query == ({"pageSize": ["1"]} if number == 1 else {"pageSize": ["1"], "pageNumber": ["2"]})
            assert pages.next_token == ("2" if number == 1 else None)
            check_signature(calls[-1])
        assert not pages.has_next


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_numbered_lists_forward_tokens_as_page_number(listener, use_async):
    endpoint, replies, calls = listener
    client = AgentSandbox(endpoint=endpoint, credential=credential())
    for resource in ("Team", "ApiKey"):
        api = getattr(client, ("Async" if use_async else "") + resource)
        for token in ("01", "+1", " 1 ", "２", "一页", "1.5", "word", ""):
            replies.append((400, {"x-acs-request-id": "page-error"}, b'{"Code":"InvalidPage"}'))
            with pytest.raises(CloudApiError) as caught:
                result = api.list(next_token=token).next_items()
                if use_async:
                    asyncio.run(result)
            assert (caught.value.status_code, caught.value.code, caught.value.request_id) == (400, "InvalidPage", "page-error")
            assert parse_qs(urlsplit(calls[-1][1]).query, keep_blank_values=True) == {"pageNumber": [token]}
            check_signature(calls[-1])


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize("size, number", [(0, 0), (-2, -3), (101, 10001)])
def test_signed_list_pagination_limits_are_decided_by_the_service(listener, use_async, size, number):
    endpoint, replies, calls = listener
    client = AgentSandbox(endpoint=endpoint, credential=credential())
    for resource, options in (
        ("Team", {"page_number": number}), ("ApiKey", {"next_token": str(number)}),
        ("Template", {"team_id": "t"}), ("Volume", {}), ("Snapshot", {}), ("Quota", {}),
        ("Sandbox", {"team_id": "t", "resource_tags": [{"tag_key": "a", "tag_value": "b"}]}),
        ("CustomDomain", {"page_number": number}),
    ):
        replies.append((400, {"x-acs-request-id": resource}, b'{"Code":"InvalidParameter"}'))
        api = getattr(client, ("Async" if use_async else "") + resource)
        with pytest.raises(CloudApiError) as caught:
            result = api.list(max_results=size, **options).next_items()
            if use_async:
                asyncio.run(result)
        assert (caught.value.status_code, caught.value.request_id) == (400, resource)
        query = parse_qs(urlsplit(calls[-1][1]).query)
        assert query["pageSize" if resource in ("Team", "ApiKey") else "maxResults"] == [str(size)]
        if options.keys() & {"page_number", "next_token"}:
            assert query["pageNumber"] == [str(number)]
            assert "nextToken" not in query
        check_signature(calls[-1])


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

    for token in ("", "raw:+/=", "tpl:ordinary:", native_cursor):
        pages = resource.list(team_id="t", prefix=prefix, next_token=token)
        replies.append((200, {"x-acs-request-id": "native"}, json.dumps({"templates": [], "nextToken": native_cursor}).encode()))
        if token == native_cursor:
            with pytest.raises(PaginationContractError, match="cursor") as failure:
                read()
            assert failure.value.request_id == "native"
        else:
            assert read() == [] and pages.next_token == "tpl:ordinary:" + native_cursor
        assert parse_qs(urlsplit(captures[-1][1]).query, keep_blank_values=True) == {
            "teamID": ["t"], "prefix": [prefix], "nextToken": [token]}
        check_signature(captures[-1])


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
@pytest.mark.parametrize("resource", ["Template", "Sandbox"])
def test_empty_service_cursor_ends_the_original_page(listener, use_async, resource):
    endpoint, replies, captures = listener
    client = AgentSandbox(endpoint=endpoint, sandbox_endpoint=endpoint, credential=credential(),
                          api_key="fixture", api_key_team_id="t")
    if resource == "Template":
        replies.append((200, {}, b'{"templates":[],"nextToken":""}'))
    else:
        replies.append((200, {"X-Next-Token": ""}, b'[]'))
    pager = getattr(client, ("Async" if use_async else "") + resource).list(team_id="t", next_token="")
    assert (asyncio.run(pager.next_items()) if use_async else pager.next_items()) == []
    assert pager.last_result.next_token == "" and pager.next_token is None and not pager.has_next
    assert len(captures) == 1
    query = parse_qs(urlsplit(captures[0][1]).query, keep_blank_values=True)
    assert query["nextToken"] == [""]
    if resource == "Sandbox":
        assert urlsplit(captures[0][1]).path == "/v2/sandboxes" and query == {"nextToken": [""]}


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
def test_template_size_without_team_is_one_native_request(listener, use_async, monkeypatch):
    monkeypatch.setenv("AGENT_SANDBOX_TEMPLATE_PROFILES", '[{"cpu":4,"memory_size":8192}]')
    endpoint, replies, calls = listener
    client = AgentSandbox(endpoint=endpoint, credential=credential())
    templates = client.AsyncTemplate if use_async else client.Template
    replies.append((200, {}, b'{"templateID":"fixed"}'))
    request = templates.create("ordinary", runtime_config={"cpu": 2, "memory_size": 4096})
    result = asyncio.run(request) if use_async else request
    assert result.template.template_id == "fixed" and len(calls) == 1
    assert json.loads(calls[0][3]) == {"name": "ordinary", "runtimeConfig": {
        "cpu": 2, "memorySize": 4096, "sandboxConfig": {"generation": 2}}}
    check_signature(calls[0])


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

    for cpu, memory in ((0.5, 2048), (0.1, 2048), (0, 2048), (-2, 1024), (1, 0), (1, -1),
                        (16777217, 2048), (2**128, 2048), (2, 2**31)):
        count = len(calls)
        if action == "update":
            replies.append((200, {}, b'{"templateID":"tpl","teamID":"team","name":"ordinary"}'))
        replies.append((400, {"X-Acs-Request-Id": "size-error"}, b'{"Code":"InvalidParameter"}'))
        with pytest.raises(CloudApiError) as rejected:
            submit({"cpu": cpu, "memory_size": memory})
        assert (rejected.value.code, rejected.value.status_code, rejected.value.request_id) == (
            "InvalidParameter", 400, "size-error")
        assert len(calls) == count + (1 if action == "create" else 2)
        body = json.loads(calls[-1][3])
        if action == "create":
            assert body["name"] == "tpl" and "resourceTags" not in body
        assert (body["runtimeConfig"]["cpu"], body["runtimeConfig"]["memorySize"]) == (cpu, memory)
        check_signature(calls[-1])


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize("action", ["create", "update"])
def test_template_lifecycle_hook_reaches_pop(listener, use_async, action):
    endpoint, replies, calls = listener
    client = AgentSandbox(endpoint=endpoint, credential=credential())
    templates = client.AsyncTemplate if use_async else client.Template
    command = ["/bin/echo", "pre stop", ""]

    def submit(pre_stop):
        request = getattr(templates, action)("tpl", team_id="team", runtime_config={
            "lifecycle_hook_config": {"pre_stop": pre_stop},
        })
        return asyncio.run(request) if use_async else request

    for pre_stop, expected, status in (
        ({"exec": {"command": command}, "timeout_seconds": 5}, {"exec": {"command": command}, "timeoutSeconds": 5}, 200),
        ({"exec": {"command": []}, "timeout_seconds": None}, {"exec": {"command": []}, "timeoutSeconds": None}, 200),
        ({"exec": {"command": command}}, {"exec": {"command": command}}, 200),
        ({"exec": {"command": command}, "timeout_seconds": 0}, {"exec": {"command": command}, "timeoutSeconds": 0}, 400),
    ):
        calls.clear()
        if action == "update":
            replies.append((200, {}, b'{"templateID":"tpl","teamID":"team","name":"ordinary"}'))
        response = b'{"Code":"InvalidParameter"}' if status == 400 else b'{"templateID":"tpl"}'
        replies.append((status, {"X-Acs-Request-Id": "hook-write"}, response))

        if status == 400:
            with pytest.raises(CloudApiError) as rejected:
                submit(pre_stop)
            assert rejected.value.status_code == 400 and rejected.value.request_id == "hook-write"
        else:
            result = submit(pre_stop)
            assert result.template.template_id == "tpl" and result.template.runtime_config is UNSET
            assert result.api_metadata.request_id == "hook-write"

        assert len(calls) == (1 if action == "create" else 2)
        assert calls[-1][0] == ("POST" if action == "create" else "PUT")
        assert json.loads(calls[-1][3])["runtimeConfig"]["lifecycleHookConfig"] == {"preStop": expected}
        check_signature(calls[-1])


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
@pytest.mark.parametrize("tag, expected, status", [
    ({"tag_key": "owner"}, {"key": "owner"}, 200),
    ({"tag_key": "owner", "tag_value": ""}, {"key": "owner", "value": ""}, 200),
    ({"tag_value": "team"}, {"value": "team"}, 400),
    ({}, {}, 400),
])
def test_sandbox_tag_filter_preserves_omissions(listener, use_async, tag, expected, status):
    endpoint, replies, captured = listener
    client = AgentSandbox(endpoint=endpoint, credential=credential())
    sandbox = client.AsyncSandbox if use_async else client.Sandbox
    payload = {"sandboxes": []} if status == 200 else {"code": "InvalidParameter", "message": "missing key"}
    replies.append((status, {"x-acs-request-id": "tag-filter"}, json.dumps(payload).encode()))
    pages = sandbox.list(team_id="t", resource_tags=[tag])

    def read():
        return asyncio.run(pages.next_items()) if use_async else pages.next_items()

    if status == 200:
        assert read() == [] and pages.last_metadata.request_id == "tag-filter"
    else:
        with pytest.raises(CloudApiError) as caught:
            read()
        assert (caught.value.status_code, caught.value.code, caught.value.request_id) == (400, "InvalidParameter", "tag-filter")
    (_, path, headers, _), = captured
    assert headers["x-acs-action"] == "ListSandboxes"
    assert json.loads(parse_qs(urlsplit(path).query)["resourceTags"][0]) == [expected]


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_empty_sandbox_tags_use_pop_without_metadata(listener, use_async):
    origin, replies, calls = listener
    client = AgentSandbox(endpoint=origin, sandbox_endpoint=origin, credential=credential(),
                          api_key="fixture", api_key_team_id="team")
    sandbox = client.AsyncSandbox if use_async else client.Sandbox

    def read(**filters):
        items = sandbox.list(team_id="team", **filters).next_items()
        return asyncio.run(items) if use_async else items

    for filters in ({}, {"metadata": {}}, {"metadata": {}, "resource_tags": []}):
        replies.append((200, {}, b'[]'))
        assert read(**filters) == []
        _, path, headers, _ = calls[-1]
        assert path == ("/v2/sandboxes?metadata=" if filters else "/v2/sandboxes")
        assert headers["X-API-Key"] == "fixture"

    replies.append((400, {"x-acs-request-id": "empty-tags"}, b'{"code":"InvalidParameter"}'))
    with pytest.raises(CloudApiError) as exc:
        read(resource_tags=[])
    assert (exc.value.code, exc.value.request_id) == ("InvalidParameter", "empty-tags")
    _, path, headers, _ = calls[-1]
    assert urlsplit(path).path == "/pop/2026-08-20/sandboxes"
    assert parse_qs(urlsplit(path).query) == {"teamID": ["team"], "resourceTags": ["[]"]}
    assert headers["x-acs-action"] == "ListSandboxes" and headers.get("X-API-Key") is None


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
    reply(200, "s-1", {"code": 200, "sandboxes": [item], "maxResults": 2, "nextToken": "asbx-name-v1.next/="})
    reply(200, "s-2", {"sandboxes": [], "maxResults": 2, "nextToken": ""})
    start = "2026-12-10T00:00:00.123+08:00"
    named = sandbox.list(team_id="t", template_name="demo", state=["running", "terminated"],
                         resource_tags=tags, max_results=2, order="desc", started_after=start, next_token="")
    assert not captured and named.query["template_name"] == "demo" and named.limit == 2
    row, = take(named)
    assert named.last_result.code == "200" and named.last_metadata.envelope_fields["code"] == 200
    assert (row.memory_size, row.template_id, row.template_name, row.resource_tags[0].tag_key) == (256, "old", "demo", "purpose")
    assert row.extra_fields["teamName"] == "test"
    assert named.next_token == "asbx-name-v1.next/=" and take(named) == [] and named.last_metadata.request_id == "s-2"
    for verb, path, headers, body in captured:
        url = urlsplit(path)
        query = parse_qs(url.query)
        assert verb == "GET" and url.path == "/pop/2026-08-20/sandboxes" and not body
        assert headers["x-acs-action"] == "ListSandboxes" and headers["x-acs-version"] == "2026-08-20"
        assert headers["Authorization"].startswith("ACS3-HMAC-SHA256") and headers.get("x-api-key") is None
        assert query["teamID"] == ["t"] and query["templateName"] == ["demo"] and query["state"] == ["running,terminated"]
        assert query["order"] == ["desc"] and query["startedAfter"] == [start]
        assert json.loads(query["resourceTags"][0]) == [{"key": "purpose", "value": "qa"}]
    assert parse_qs(urlsplit(captured[0][1]).query, keep_blank_values=True)["nextToken"] == [""]
    assert named.last_result.next_token == ""
    assert len(captured) == 2 and parse_qs(urlsplit(captured[-1][1]).query)["nextToken"] == ["asbx-name-v1.next/="]
    reply(200, "resumed", {"sandboxes": []})
    assert take(sandbox.list(**{**named.query, "next_token": "asbx-name-v1.next/="})) == []
    assert parse_qs(urlsplit(captured[-1][1]).query)["nextToken"] == ["asbx-name-v1.next/="]
    reply(200, "tags", {"sandboxes": []})
    tagged = sandbox.list(team_id="t", resource_tags=tags, metadata={})
    assert take(tagged) == [] and tagged.last_metadata.request_id == "tags"
    assert "nextToken" not in parse_qs(urlsplit(captured[-1][1]).query, keep_blank_values=True)
    assert "state" not in parse_qs(urlsplit(captured[-1][1]).query, keep_blank_values=True)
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
def test_combined_template_filters_use_only_native_sandbox_pages(listener, async_mode):
    origin, replies, calls = listener
    cloud = AgentSandbox(endpoint=origin, credential=credential())
    sandbox = cloud.AsyncSandbox if async_mode else cloud.Sandbox
    def take(page):
        return asyncio.run(page.next_items()) if async_mode else page.next_items()

    first, following = "asbx-name-v1.initial/+", "asbx-name-v1.next/="
    req = dict(team_id="team", template_id="Id-1", template_name="App Test", next_token=first, resource_tags=[])
    page = sandbox.list(**req)
    for index, token in enumerate((first, following)):
        body = {"sandboxes": [{"teamID": "team", "sandboxID": "s", "templateID": "returned",
                               "templateName": "APP TEST", "snapshotID": "snap", "state": "terminated"}],
                "nextToken": following if index == 0 else ""}
        replies.append((200, {"X-Acs-Request-Id": f"page-{index}"}, json.dumps(body).encode()))
        item, = take(page)
        assert len(calls) == index + 1 and calls[-1][2]["x-acs-action"] == "ListSandboxes"
        assert parse_qs(urlsplit(calls[-1][1]).query, keep_blank_values=True) == {
            "teamID": ["team"], "templateID": ["Id-1"], "templateName": ["App Test"],
            "nextToken": [token], "resourceTags": ["[]"]}
        assert page.query == req and page.last_metadata.request_id == f"page-{index}"
        assert (item.template_id, item.template_name, item.snapshot_id) == ("returned", "APP TEST", "snap")
        assert page.next_token == (following if index == 0 else None)
    assert not page.has_next

    for key, wire in (("template_name", "templateName"), ("template_id", "templateID")):
        replies.append((400, {"X-Acs-Request-Id": "refused"}, b'{"code":"InvalidParameter"}'))
        with pytest.raises(CloudApiError) as failure:
            take(sandbox.list(team_id="team", state=[], **{key: ""}))
        assert failure.value.request_id == "refused"
        assert calls[-1][2]["x-acs-action"] == "ListSandboxes"
        assert parse_qs(urlsplit(calls[-1][1]).query, keep_blank_values=True) == {
            "teamID": ["team"], wire: [""], "state": [""]}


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
    with pytest.raises(TypeError, match="snapshot_retention"):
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
def test_volume_update_distinguishes_omitted_empty_and_null_role(listener, asynchronous):
    origin, replies, calls = listener
    client = AgentSandbox(endpoint=origin, credential=credential())
    volume = client.AsyncVolume if asynchronous else client.Volume
    for args in ({}, {"role": ""}, {"role": None}):
        replies.append((400, {"x-acs-request-id": "volume-role"}, b'{"Code":"InvalidParameter"}'))
        with pytest.raises(CloudApiError) as failure:
            result = volume.update("id", team_id="team", vpc_config={}, **args)
            if asynchronous:
                asyncio.run(result)
        assert (failure.value.status_code, failure.value.request_id) == (400, "volume-role")
        assert json.loads(calls[-1][3]) == {"mountConfig": {"vpcConfig": {}, **args}}
        check_signature(calls[-1])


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
        replies.append((403, [("X-Request-Id", "expected"), ("X-Request-Id", "secondary")], json.dumps(body).encode()))
        with pytest.raises(CloudApiError) as failure:
            value = sandbox.get_info("sample", team_id="team")
            if asynchronous:
                asyncio.run(value)
        assert failure.value.header_values["x-request-id"] == ["expected", "secondary"]
        assert failure.value.request_id == "expected" and failure.value.message == body.get("Message", "Forbidden")
        if body:
            assert (failure.value.code, failure.value.details, failure.value.access_denied_detail) == (9, {"a": 1}, "policy")


@pytest.mark.parametrize("async_mode", [False, True])
@pytest.mark.parametrize("visible", [True, False])
def test_list_physical_template_uses_signed_list_and_page_receipt(listener, async_mode, visible):
    origin, replies, calls = listener
    cloud = AgentSandbox(endpoint=origin, credential=credential())
    sandbox = cloud.AsyncSandbox if async_mode else cloud.Sandbox
    def reply(code, request_id, payload):
        replies.append((code, {"X-Acs-Request-Id": request_id}, json.dumps(payload).encode()))
    def take(page):
        return asyncio.run(page.next_items()) if async_mode else page.next_items()

    page = sandbox.list(template_id="retired-id", team_id="team", state=["terminated"], max_results=1)
    if visible:
        reply(200, "template-read", {"templateID": "retired-id", "teamID": "team", "name": "test"})
    else:
        reply(404, "template-read", {"code": "TemplateNotFound"})
    for index in range(2):
        row = {"sandboxID": f"instance-{index}", "templateID": "retired-id", "teamID": "team", "state": "terminated"}
        reply(200, f"list-{index}", {"sandboxes": [row], "nextToken": "page-2" if index == 0 else ""})
        item, = take(page)
        assert (item.sandbox_id, item.template_id, item.state) == (row["sandboxID"], "retired-id", "terminated")
        method, path, headers, _ = calls[-1]
        assert method == "GET" and urlsplit(path).path == "/pop/2026-08-20/sandboxes"
        query = {"teamID": ["team"], "state": ["terminated"], "templateID": ["retired-id"], "maxResults": ["1"]}
        if index:
            query["nextToken"] = ["page-2"]
        assert parse_qs(urlsplit(path).query) == query
        assert headers["Authorization"] and not headers.get("X-API-Key") and page.last_metadata.request_id == f"list-{index}"
    assert not page.has_next and len(calls) == 3

    count = len(calls)
    reply(403, "permission", {"code": "Forbidden"})
    with pytest.raises(CloudApiError) as failure:
        take(sandbox.list(template_id="unreadable", team_id="team"))
    assert len(calls) == count + 1 and failure.value.request_id == "permission"
    reply(404, "retired", {"code": "TemplateNotFound"})
    reply(200, "native", {"sandboxes": [{**row, "templateID": "other", "snapshotID": "snapshot"}]})
    page = sandbox.list(template_id="retired-id", team_id="team", resource_tags=[{"tag_key": "key", "tag_value": "value"}])
    item, = take(page)
    assert (item.template_id, item.snapshot_id, page.last_metadata.request_id) == ("other", "snapshot", "native")


@pytest.mark.parametrize("async_mode", [False, True])
def test_template_alias_tags_and_build_reads(listener, async_mode):
    origin, replies, calls = listener
    cloud = AgentSandbox(endpoint=origin, sandbox_endpoint=origin, api_key="sample", api_key_team_id="team")
    family = cloud.AsyncTemplate if async_mode else cloud.Template
    def call(method, *args, **options):
        result = method(*args, team_id="team", **options)
        return asyncio.run(result) if async_mode else result
    def reply(code, body):
        replies.append((code, {"X-Request-Id": "this-read"}, json.dumps(body).encode()))

    for code, expected in ((200, True), (403, True), (404, False)):
        reply(code, {"templateID": "id"} if code == 200 else {"code": "NotVisible"})
        assert call(family.exists, "owner/name") is expected
        assert urlsplit(calls[-1][1]).path == "/templates/aliases/owner%2Fname"
    reply(200, {"templateID": "id"})
    assert call(family.alias_exists, "alias") is True
    reply(401, {"code": "InvalidKey"})
    with pytest.raises(CloudApiError) as failure:
        call(family.alias_exists, "alias")
    assert (failure.value.status_code, failure.value.request_id) == (401, "this-read")

    data = [{"tag": "stable", "createdAt": "2026-12-12T00:00:00Z", "buildID": "b", "additional": []}]
    reply(200, data)
    tags = call(family.get_tags, "owner/name")
    assert tags.items == data and tags.api_metadata.request_id == "this-read"
    assert calls[-1][1] == "/templates/owner%2Fname/tags"
    body = {"templateID": "t", "buildID": "b", "status": "ready", "logs": [], "logEntries": [{"custom": 1}],
            "reason": None, "extra": False}
    reply(200, body)
    result = call(family.get_build_status, "t", "b", logs_offset=0)
    assert calls[-1][1] == "/templates/t/builds/b/status?logsOffset=0"
    assert (result.template_id, result.build_id, result.status, result.log_entries, result.logs, result.reason,
            result.extra_fields, result.api_metadata.request_id) == ("t", "b", "ready", [{"custom": 1}], [], None,
                                                                       {"extra": False}, "this-read")
    reply(200, {**body, "status": ""})
    assert call(family.get_build_status, "t", "b").status == ""
    reply(200, {**body, "status": None})
    with pytest.raises(CloudResponseContractError):
        call(family.get_build_status, "t", "b")
    reply(200, {key: body[key] for key in ("templateID", "buildID", "status")})
    with pytest.raises(CloudResponseContractError) as missing_logs:
        call(family.get_build_status, "t", "b")
    assert calls[-1][1] == "/templates/t/builds/b/status" and missing_logs.value.request_id == "this-read"
    reply(200, {**body, "logs": None})
    with pytest.raises(CloudResponseContractError):
        call(family.get_build_status, "t", "b")
    reply(201, {"buildID": "b", "tags": ["stage"], "new": False})
    assigned = call(family.assign_tags, "owner/name:base", "stage")
    assert (assigned.build_id, assigned.tags, assigned.extra_fields) == ("b", ["stage"], {"new": False})
    assert calls[-1][:2] == ("POST", "/templates/tags")
    assert json.loads(calls[-1][-1]) == {"target": "owner/name:base", "tags": ["stage"]}
    reply(204, None)
    removed = call(family.remove_tags, "owner/name", ["stage", "other"])
    assert removed.api_metadata.request_id == "this-read" and calls[-1][:2] == ("DELETE", "/templates/tags")
    assert json.loads(calls[-1][-1]) == {"name": "owner/name", "tags": ["stage", "other"]}
    assert all(headers["X-API-Key"] == "sample" for _, _, headers, _ in calls)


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


@pytest.mark.parametrize("async_mode", [False, True])
def test_template_lookup_credential_errors_and_tag_write_no_replay(listener, async_mode):
    origin, replies, calls = listener
    signed = AgentSandbox(endpoint=origin, sandbox_endpoint=origin, credential=credential())
    scoped = AgentSandbox(endpoint=origin, sandbox_endpoint=origin, api_key_team_id="team", api_key="sample", retries=2)
    def resource(client):
        return client.AsyncTemplate if async_mode else client.Template
    def call(fn, *args):
        value = fn(*args, team_id="team")
        return asyncio.run(value) if async_mode else value

    for status in (403, 404):
        replies.append((status, {"X-Acs-Request-Id": "credential-read"}, b'{"code":"UnableToReadKey"}'))
        with pytest.raises(CloudApiError) as denied:
            call(resource(signed).alias_exists, "name")
        assert denied.value.request_id == "credential-read"
        assert urlsplit(calls[-1][1]).path == "/pop/2026-08-20/api-keys"
    for fn in (resource(scoped).assign_tags, resource(scoped).remove_tags):
        before = len(calls)
        replies.append((429, {"X-Request-Id":"write-attempt", "Retry-After":"0"}, b'{"code":"Limited"}'))
        with pytest.raises(CloudApiError) as limited:
            call(fn, "name", [])
        assert limited.value.request_id == "write-attempt" and len(calls) == before + 1
        assert json.loads(calls[-1][-1])["tags"] == []


@pytest.mark.parametrize("async_mode", [False, True])
def test_template_build_routes(listener, async_mode):
    origin, replies, calls = listener
    cloud = AgentSandbox(endpoint=origin, sandbox_endpoint=origin, api_key="local", api_key_team_id="t")
    resource = cloud.AsyncTemplate if async_mode else cloud.Template
    def reply(status, rid, data):
        replies.append((status, {"X-Request-Id": rid}, b"" if data is None else json.dumps(data).encode()))
    def call(fn, recipe, **opts):
        result = fn(recipe, team_id="t", **opts)
        return asyncio.run(result) if async_mode else result

    reserved = {"templateID": "template", "buildID": "build", "tags": ["stable"], "names": ["demo"],
                "aliases": [], "public": False, "x-extra": 0}
    record = {"timestamp": "2026-12-12T00:00:00Z", "level": "info", "message": "one log"}
    def poll(state, logs, reason=None):
        return {"templateID":"template", "buildID":"build", "status":state, "logs":[], "logEntries":logs, "reason":reason}

    recipe = cloud.Template().from_image("example/image").run_cmd("echo hello", user="app:staff")
    recipe.set_user("0:users").set_envs({"build-label": "one\nRUN echo two"})
    with pytest.raises(ValueError, match="ENV"):
        resource.to_dockerfile(recipe)
    reply(202, "reserve", reserved)
    reply(202, "trigger", None)
    logs = []
    info = call(resource.build_in_background, recipe, name="demo", alias="ignored", tags=[], cpu_count=0,
                memory_mb=4096, min_free_disk_mb=0, skip_cache=True, on_build_logs=logs.append)
    assert (info.template_id, info.build_id, info.name, info.alias, info.tags) == ("template","build","demo","demo",["stable"])
    assert (info.request_metadata.request_id, info.api_metadata.request_id, info.extra_fields["x-extra"]) == ("reserve","trigger",0)
    assert calls[0][:2] == ("POST","/v3/templates")
    assert json.loads(calls[0][-1]) == {"name":"demo","tags":[],"cpuCount":0,"memoryMB":4096,"minFreeDiskMb":0}
    assert calls[1][:2] == ("POST","/v2/templates/template/builds/build")
    assert json.loads(calls[1][-1]) == {"fromImage":"example/image","force":True,
                                        "steps":[{"type":"RUN","args":["echo hello","app:staff"],"force":False},
                                                 {"type":"USER","args":["0:users"],"force":False},
                                                 {"type":"ENV","args":["build-label","one\nRUN echo two"],"force":False}]}
    assert len(calls) == 2 and logs
    # A foreground build reads through the terminal page until its entries are exhausted.
    reply(202,"r2",reserved)
    reply(202,"t2",None)
    reply(200,"queued",poll("queued", []))
    reply(200,"waiting",poll("waiting", [{**record, "level": "notice"}]))
    reply(200,"ready",poll("ready", [record]))
    reply(200,"tail",poll("ready", []))
    logs.clear()
    done = call(resource.build, recipe, name="", alias="fallback", cpu_count=0.5, min_free_disk_mb=1536, on_build_logs=logs.append)
    assert (done.name,done.api_metadata.request_id,done.request_metadata.request_id)==("fallback","t2","r2")
    assert [parse_qs(urlsplit(item[1]).query)["logsOffset"] for item in calls[-4:]] == [["0"],["0"],["1"],["2"]]
    assert [entry.level for entry in logs if entry.message == "one log"] == ["notice", "info"]
    assert logs[0].message == "Build started" and logs[-1].message == "Build finished"
    assert json.loads(calls[2][-1]) == {"name":"fallback","cpuCount":0.5,"minFreeDiskMb":1536} and json.loads(calls[3][-1])["force"] is False
    for method, args in ((resource.build, {"name": ""}), (resource.build_in_background, {})):
        reply(400, "name-error", {"code": "InvalidName", "message": "empty name"})
        with pytest.raises(CloudApiError) as invalid:
            call(method, recipe, **args)
        assert calls[-1][:2] == ("POST", "/v3/templates")
        assert json.loads(calls[-1][-1]) == ({"name": ""} if "name" in args else {})
        assert (invalid.value.status_code, invalid.value.code, invalid.value.request_id) == (400, "InvalidName", "name-error")
    for state in (UNSET, None, 1):
        body = poll(state, [])
        if state is UNSET:
            del body["status"]
        reply(202, "reserved", reserved)
        reply(202, "trigger", None)
        reply(200, "invalid-status", body)
        with pytest.raises(CloudResponseContractError) as malformed:
            call(resource.build, recipe, name="demo")
        assert (malformed.value.field_path, malformed.value.request_id) == ("$.status", "invalid-status")
    reply(400, "cpu-error", {"code":"InvalidParameter","message":"CPU refused by the gateway"})
    with pytest.raises(CloudApiError) as rejected:
        call(resource.build_in_background, recipe, name="demo", cpu_count=-0.5)
    assert json.loads(calls[-1][-1]) == {"name": "demo", "cpuCount": -0.5}
    assert (rejected.value.status_code, rejected.value.request_id) == (400, "cpu-error")
    reply(202, "reserved-error", reserved)
    reply(400, "trigger-error", {"code":"InvalidStep","message":"regional refusal"})
    with pytest.raises(CloudApiError) as denied:
        call(resource.build_in_background, recipe, name="demo")
    assert (denied.value.status_code, denied.value.code, denied.value.message, denied.value.request_id,
            denied.value.template_id, denied.value.build_id) == (400,"InvalidStep","regional refusal","trigger-error","template","build")
    reply(202, "reserve-fail",reserved)
    reply(202, "trigger-fail",None)
    reply(200, "status-error",poll("error", [], {"message":"build failed at step"}))
    with pytest.raises(CloudApiError) as failed:
        call(resource.build, recipe, name="demo")
    assert (failed.value.code, failed.value.message, failed.value.request_id)==("error", "build failed at step","status-error")
    assert all(headers["X-API-Key"] == "local" for _, _, headers, _ in calls)

    endings = []
    def fail_on_end(entry):
        if entry.message == "Build finished":
            endings.append(entry)
            raise ValueError("log sink failed")

    reply(202, "reserved-error", reserved)
    reply(400, "trigger-error", {"code":"InvalidStep","message":"regional refusal"})
    with pytest.raises(CloudApiError) as primary:
        call(resource.build, recipe, name="demo", on_build_logs=fail_on_end)
    assert (primary.value.request_id, primary.value.build_id) == ("trigger-error", "build")
    reply(202, "reserved-ok", reserved)
    reply(202, "started", None)
    reply(200, "ready", poll("ready", []))
    with pytest.raises(ValueError, match="log sink failed") as callback:
        call(resource.build, recipe, name="demo", on_build_logs=fail_on_end)
    assert callback.value.request_metadata.request_id == "reserved-ok" and len(endings) == 2


@pytest.mark.parametrize("async_mode", [False, True])
def test_template_copy_input_matches_cache_request(listener, tmp_path, async_mode):
    origin, replies, calls = listener
    cloud = AgentSandbox(endpoint=origin, sandbox_endpoint=origin, api_key="local", api_key_team_id="t")
    resource = cloud.AsyncTemplate if async_mode else cloud.Template
    recipe = resource(file_context_path=tmp_path).from_image("sample").copy("src", "/file")

    def submit():
        result = resource.build_in_background(recipe, name="demo", team_id="t")
        return asyncio.run(result) if async_mode else result

    source = tmp_path / "src"
    def lookup():
        source.write_bytes(b"new")
        return json.dumps({"present": False, "url": origin + "/upload"}).encode()

    replies.extend([(202, {"X-Request-Id": "allocated"}, b'{"templateID":"t","buildID":"b","tags":[]}'),
                    (200, {}, lookup), (200, {}, b""), (202, {}, b"")])
    with pytest.raises(ValueError):
        submit()
    assert not calls

    source.write_bytes(b"old")
    with pytest.raises(CloudApiError) as changed:
        submit()
    assert [call[0] for call in calls] == ["POST", "GET"]
    assert "COPY files changed" in changed.value.message
    assert (changed.value.template_id, changed.value.build_id, changed.value.request_metadata.request_id) == ("t", "b", "allocated")


@pytest.mark.parametrize("async_mode", [False, True])
def test_template_build_copy_streams_archive_without_team_credentials(listener, tmp_path, async_mode):
    import io
    import tarfile
    import e2b
    origin, replies, calls = listener
    cloud = AgentSandbox(endpoint=origin, sandbox_endpoint=origin, api_key="team-key", api_key_team_id="t",
                         api_headers={"X-Client":"control"})
    resource = cloud.AsyncTemplate if async_mode else cloud.Template
    (tmp_path / "src").write_bytes(b"artifact\x00\xff")
    recipe = e2b.Template(file_context_path=str(tmp_path)).from_image("sample").copy("src", "/file", gzip=False)
    reserved = {"templateID":"t", "buildID":"b", "public":False, "tags":[], "names":[], "aliases":[]}
    def reply(status, data, rid):
        replies.append((status, {"X-Request-Id":rid}, b"" if data is None else json.dumps(data).encode()))
    reply(202,reserved,"reserve")
    link = {"present": False, "url": origin + "/storage?signature=test", "headers": {"X-Upload": "required", "content-length": "9"}}
    reply(200, link, "link")
    reply(200,None,"storage")
    reply(202,None,"trigger")
    value = resource.build_in_background(recipe, "copy", team_id="t")
    result = asyncio.run(value) if async_mode else value
    assert result.api_metadata.request_id == "trigger" and len(calls) == 4
    assert calls[1][0] == "GET" and calls[1][1].startswith("/templates/t/files/")
    assert calls[1][1].rsplit("/",1)[-1] == json.loads(calls[3][-1])["steps"][0]["filesHash"]
    method, path, headers, content = calls[2]
    assert (method,path,headers.get("X-Upload")) == ("PUT","/storage?signature=test","required")
    assert headers.get("X-API-Key") is None and headers.get("X-Client") is None
    assert int(headers["Content-Length"]) == len(content)
    with tarfile.open(fileobj=io.BytesIO(content)) as archive:
        assert any(archive.extractfile(item).read() == b"artifact\x00\xff" for item in archive.getmembers() if item.isfile())

    reply(202, reserved, "reserve")
    reply(200, link, "link")
    reply(403, {"code": "Expired", "message": "URL expired", "requestId": "put-id"}, "gateway-id")
    with pytest.raises(CloudApiError) as rejected:
        value = resource.build_in_background(recipe, "copy", team_id="t")
        if async_mode:
            asyncio.run(value)
    assert (rejected.value.request_id, rejected.value.code, rejected.value.build_id) == ("put-id", "Expired", "b")
    assert len(calls) == 7 and calls[-1][0] == "PUT"


@pytest.mark.parametrize("async_mode", [False, True])
@pytest.mark.parametrize("follow", [None, False, True])
def test_template_copy_symlink_targets_and_archive(listener, tmp_path, async_mode, follow):
    import io
    import os
    import tarfile
    from e2b import Template

    origin, replies, calls = listener
    cloud = AgentSandbox(endpoint=origin, sandbox_endpoint=origin, api_key="team-key", api_key_team_id="t")
    resource = cloud.AsyncTemplate if async_mode else cloud.Template
    context = tmp_path / "context"
    for path, content in {"context/inside": "same-workspace", "assets/logo": "asset", "assets/sub/config": "conf"}.items():
        file = tmp_path / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content)
    links = {"in-link": "inside", "asset-link": "../assets/logo", "sub-link": "../assets/sub", "dangling": "missing"}
    opts = {} if follow is None else {"resolve_symlinks": follow}
    for name, target in links.items():
        (context / name).symlink_to(target)
        def recipe(builder):
            return builder(file_context_path=context).from_image("base").copy(name, "/app", gzip=False, **opts)

        ours = recipe(resource)
        assert resource.to_json(ours) == Template.to_json(recipe(Template))
        entries = [
            (202, {"templateID": "t", "buildID": "b", "tags": []}),
            (200, {"present": False, "url": origin + "/storage"}),
        ]
        if name != "dangling" or not follow:
            entries.extend([(200, {}), (202, {})])
        replies.extend((status, {}, json.dumps(body).encode()) for status, body in entries)
        before = len(calls)
        def submit():
            result = resource.build_in_background(ours, "copy", team_id="t")
            return asyncio.run(result) if async_mode else result

        if name == "dangling" and follow:
            with pytest.raises(CloudApiError) as caught:
                submit()
            assert isinstance(caught.value.cause, FileNotFoundError)
            assert [call[0] for call in calls[before:]] == ["POST", "GET"]
            continue
        submit()
        assert [call[0] for call in calls[before:]] == ["POST", "GET", "PUT", "POST"]
        with tarfile.open(fileobj=io.BytesIO(calls[before + 2][3])) as archive:
            actual = {}
            for entry in archive:
                if entry.issym():
                    actual[entry.name] = "link=" + entry.linkname
                elif entry.isdir():
                    actual[entry.name] = "directory"
                else:
                    actual[entry.name] = archive.extractfile(entry).read().decode()
        want = {name: "link=" + target}
        if follow:
            want[name] = {"in-link": "same-workspace", "asset-link": "asset", "sub-link": "directory"}[name]
        if name == "sub-link":
            want["sub-link/config"] = "conf"
        assert actual == want
    if follow:
        file = tmp_path / "assets/logo"
        file.chmod(0)
        if not os.access(file, os.R_OK):
            with pytest.raises(PermissionError):
                resource.to_json(resource(file_context_path=context).from_image("base").copy("asset-link", "/app", **opts))


@pytest.mark.parametrize("async_mode", [False, True])
def test_template_build_cached_file_reaches_real_trigger_error(listener, tmp_path, async_mode):
    import e2b
    origin, replies, calls = listener
    cloud = AgentSandbox(endpoint=origin, sandbox_endpoint=origin, api_key="team-key", api_key_team_id="t")
    resource = cloud.AsyncTemplate if async_mode else cloud.Template
    (tmp_path / "cached").write_text("sample")
    recipe = e2b.Template(file_context_path=str(tmp_path)).from_image("sample").copy("cached", "/file")
    for status, url in ((200, None), (201, "")):
        before = len(calls)
        for response, request_id, body in (
            (202, "reserve", {"templateID":"t","buildID":"b","tags":[]}),
            (status, "cache", {"present":True, "url":url}),
            (400, "trigger", {"code":"InvalidStep", "message":"steps are not supported without steps-to-start-command"}),
        ):
            replies.append((response, {"X-Request-Id":request_id}, json.dumps(body).encode()))
        with pytest.raises(CloudApiError) as rejected:
            value = resource.build_in_background(recipe, "copy", team_id="t")
            if async_mode:
                asyncio.run(value)
        assert len(calls) == before + 3
        assert (rejected.value.status_code, rejected.value.code, rejected.value.request_id) == (400, "InvalidStep", "trigger")
        assert rejected.value.message == "steps are not supported without steps-to-start-command"

    before = len(calls)
    replies.append((202, {"X-Request-Id":"allocated"}, b'{"templateID":"t","buildID":"b","tags":[]}'))
    replies.append((200, {"X-Request-Id":"missing-url"}, b'{"present":false,"url":null}'))
    with pytest.raises(CloudResponseContractError) as invalid:
        value = resource.build_in_background(recipe, "copy", team_id="t")
        if async_mode:
            asyncio.run(value)
    assert len(calls) == before + 2 and calls[-1][0] == "GET"
    assert (invalid.value.template_id, invalid.value.build_id, invalid.value.request_id) == ("t", "b", "missing-url")


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_native_sandbox_list_accepts_sparse_tags_and_new_response_fields(listener, use_async):
    endpoint, replies, calls = listener
    cloud = AgentSandbox(endpoint=endpoint, credential=credential())
    sandbox = cloud.AsyncSandbox if use_async else cloud.Sandbox
    row = {"teamID": "t", "sandboxID": "one", "futureItem": "item",
           "network": {"allowPublicTraffic": False, "futureNetwork": "network",
                       "egressProxy": {"address": "proxy", "password": "private"}},
           "resourceTags": [{"tagKey": "owner", "futureTag": "tag"}, {"tagValue": ""}]}
    replies.append((200, {"X-Acs-Request-Id": "list"}, json.dumps({"sandboxes": [row]}).encode()))
    page = sandbox.list(team_id="t", template_name="demo")
    (item,) = asyncio.run(page.next_items()) if use_async else page.next_items()
    assert len(calls) == 1 and page.last_metadata.request_id == "list"
    assert item.extra_fields["futureItem"] == "item" and item.network.allow_public_traffic is False
    assert item.network.extra_fields["futureNetwork"] == "network"
    assert "password" not in item.network.egress_proxy.extra_fields
    first, second = item.resource_tags
    assert first.tag_key == "owner" and first.tag_value is UNSET and first.extra_fields["futureTag"] == "tag"
    assert second.tag_key is UNSET and second.tag_value == ""


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_template_detail_accepts_new_nested_response_fields(listener, use_async):
    endpoint, replies, calls = listener
    cloud = AgentSandbox(endpoint=endpoint, credential=credential())
    templates = cloud.AsyncTemplate if use_async else cloud.Template
    body = {"teamID": "t", "templateID": "tpl", "name": "demo",
            "buildConfig": {"envdInject": {"enabled": True, "futureMode": "auto"}}}
    replies.append((200, {"X-Acs-Request-Id": "detail"}, json.dumps(body).encode()))
    call = templates.get_info("tpl", team_id="t")
    result = asyncio.run(call) if use_async else call
    assert len(calls) == 1 and result.request_id == "detail"
    inject = result.template.build_config.envd_inject
    assert inject.enabled is True and inject.extra_fields["futureMode"] == "auto"


@pytest.mark.parametrize("async_mode", [False, True])
def test_gateway_ids_are_one_escaped_segment(listener, async_mode):
    origin, replies, calls = listener
    client = AgentSandbox(endpoint=origin, sandbox_endpoint=origin, api_key="sample", api_key_team_id="team")
    sandbox = client.AsyncSandbox if async_mode else client.Sandbox
    snapshot = client.AsyncSnapshot if async_mode else client.Snapshot
    template = client.AsyncTemplate if async_mode else client.Template
    for method, value, path in (
        (sandbox.get_info, "..", "/sandboxes/%2E%2E"),
        (snapshot.create, ".", "/sandboxes/%2E/snapshots"),
        (snapshot.delete, "..", "/templates/%2E%2E"),
        (template.get_tags, ".", "/templates/%2E/tags"),
    ):
        replies.append((400, {"X-Request-Id": "escaped"}, b'{"code":"InvalidId"}'))
        with pytest.raises(CloudApiError) as failure:
            result = method(value, team_id="team")
            if async_mode:
                asyncio.run(result)
        assert failure.value.request_id == "escaped"
        assert calls[-1][1] == path


@pytest.mark.parametrize("asynchronous", [False, True])
@pytest.mark.parametrize("resource_name,wire_key", [
    ("Team", "teams"), ("ApiKey", "apiKeys"), ("Template", "templates"), ("Sandbox", "sandboxes"),
    ("Quota", "quotas"), ("Volume", "volumes"), ("Snapshot", "snapshots"), ("CustomDomain", "customDomains"),
])
def test_null_next_token_ends_public_page(listener, asynchronous, resource_name, wire_key):
    origin, replies, calls = listener
    cloud = AgentSandbox(endpoint=origin, credential=credential(), sandbox_endpoint=origin,
                         api_key="local-key", api_key_team_id="t")
    resource = getattr(cloud, ("Async" if asynchronous else "") + resource_name)
    payload = {wire_key: [], "nextToken": None}
    if resource_name in ("Team", "ApiKey"):
        payload.update(pageNumber=1, pageSize=10, total=0)
    replies.append((200, {"X-Request-Id": "last-page"}, json.dumps(payload).encode()))
    options = {} if resource_name in ("Team", "Quota", "CustomDomain") else {"team_id": "t"}
    if resource_name == "Sandbox":
        options["resource_tags"] = [{"tag_key": "stage"}]
    pages = resource.list(**options)
    result = asyncio.run(pages.next_items()) if asynchronous else pages.next_items()
    assert result == [] and not pages.has_next and pages.next_token is None
    assert pages.last_metadata.request_id == "last-page"
    assert len(calls) == 1


@pytest.mark.parametrize("asynchronous", [False, True])
def test_domain_numeric_successor_clears_stale_cursor_and_page_size(listener, asynchronous):
    origin, replies, calls = listener
    cloud = AgentSandbox(endpoint=origin, credential=credential())
    resource = cloud.AsyncCustomDomain if asynchronous else cloud.CustomDomain
    for number, names in ((1, range(5)), (2, range(5, 8))):
        payload = {"customDomains": [{"domainName": f"d{i}.example.test"} for i in names],
                   "pageNumber": number, "pageSize": 5, "total": 8, "nextToken": None}
        replies.append((200, {"X-Request-Id": f"domain-{number}"}, json.dumps(payload).encode()))
    pages = resource.list(max_results=10, next_token="prior")
    def read():
        return asyncio.run(pages.next_items()) if asynchronous else pages.next_items()
    assert len(read()) == 5 and pages.has_next
    assert len(read()) == 3 and not pages.has_next
    assert parse_qs(urlsplit(calls[0][1]).query) == {
        "maxResults": ["10"], "nextToken": ["prior"]}
    assert parse_qs(urlsplit(calls[1][1]).query) == {
        "pageNumber": ["2"], "pageSize": ["5"]}
    assert pages.query["max_results"] == 10 and pages.query["next_token"] == "prior"
    assert pages.last_metadata.request_id == "domain-2"
