"""Exercise the opt-in gateway header and results through both public modes."""

import asyncio
import json
from types import SimpleNamespace

import httpx
import pytest

from alibabacloud_credentials.client import Client as CredentialClient
from alibabacloud_credentials.models import Config

from agent_sandbox_sdk import AgentSandbox, ApiClient, CloudApiError, ConnectionConfig, UNSET
from agent_sandbox_sdk import _preview_control


TEAM_ID = "example-team"
DOMAIN = "cn-hangzhou.e2b.fc.aliyuncs.com"
CONNECTION = {
    "sandboxID": "instance-id",
    "domain": DOMAIN,
    "envdVersion": "0.6.1",
    "envdAccessToken": "fixture-instance-token",
}
KEY = "6009f86c-4988-4b92-9740-20ca461b021d"


@pytest.fixture(params=(False, True), ids=("sync", "async"))
def gateway(request, monkeypatch):
    requests = []
    replies = []

    def respond(outgoing):
        requests.append(outgoing)
        response = replies.pop(0)
        if isinstance(response, Exception):
            raise response
        return response

    transport = httpx.MockTransport(respond)
    monkeypatch.setattr(_preview_control, "httpx", SimpleNamespace(
        Request=httpx.Request,
        Client=lambda **options: httpx.Client(transport=transport, **options),
        AsyncClient=lambda **options: httpx.AsyncClient(transport=transport, **options),
    ))
    client = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com", api_key="fixture-key",
                          api_key_team_id=TEAM_ID, retries=4)
    resource = client.AsyncSandbox if request.param else client.Sandbox

    def create(**options):
        operation = resource.create(template_id="actual-template", team_id=TEAM_ID, **options)
        return asyncio.run(operation) if request.param else operation

    yield SimpleNamespace(client=client, create=create, requests=requests, replies=replies)
    assert not replies


def test_explicit_replay_preserves_request_and_creation_receipt(gateway):
    first_response = httpx.Response(201, json=CONNECTION, headers={"x-request-id": "original"})
    gateway.replies.extend([first_response, httpx.Response(201, json=CONNECTION, headers={"x-request-id": "original"})])
    options = {"idempotency_key": KEY, "metadata": None, "env_vars": None, "network": None}
    first, second = gateway.create(**options), gateway.create(**options)
    for sandbox in (first, second):
        assert sandbox.sandbox_id == "instance-id"
        assert sandbox.result.api_metadata.request_id == "original"
        assert sandbox.result.api_metadata.status_code == 201
        assert sandbox.result.sandbox.domain == DOMAIN
    assert len(gateway.requests) == 2
    for request in gateway.requests:
        assert (request.method, request.url.path, request.url.query) == ("POST", "/sandboxes", b"")
        assert request.headers.get_list("Idempotency-Key") == [KEY]
        assert json.loads(request.content) == {
            "templateID": "actual-template", "secure": True, "metadata": None, "envVars": None, "network": None,
        }
    assert gateway.requests[0].content == gateway.requests[1].content


def test_keyless_request_and_legacy_header_are_supported(gateway):
    gateway.replies.extend(httpx.Response(201, json=CONNECTION) for _ in range(3))
    gateway.create(metadata={}, env_vars={}, network={})
    gateway.create(api_headers={"iDeMpOtEnCy-KeY": KEY})
    gateway.create(idempotency_key=KEY, api_headers={"IDEMPOTENCY-KEY": KEY})
    assert gateway.requests[0].headers.get("Idempotency-Key") is None
    assert json.loads(gateway.requests[0].content) == {
        "templateID": "actual-template", "secure": True, "metadata": {}, "envVars": {}, "network": {},
    }
    for request in gateway.requests[1:]:
        assert request.headers.get_list("Idempotency-Key") == [KEY]
        assert json.loads(request.content) == {"templateID": "actual-template", "secure": True}
    with pytest.raises(ValueError, match="conflicts"):
        gateway.create(idempotency_key=KEY, api_headers={"Idempotency-Key": "another-key"})
    assert len(gateway.requests) == 3


def test_header_is_not_forwarded_to_ram_template_lookup(gateway):
    reads = []

    def lookup(action, **kwargs):
        reads.append((action, kwargs))
        return 200, {"x-request-id": "template-read"}, {
            "templateID": "actual-template", "teamID": TEAM_ID, "name": "fixed", "status": {"state": "ready"},
            "runtimeConfig": {"cpu": 1, "memorySize": 2048},
        }

    async def lookup_async(action, **kwargs):
        return lookup(action, **kwargs)

    gateway.client._transport.request = lookup
    gateway.client._transport.request_async = lookup_async
    gateway.replies.append(httpx.Response(201, json={**CONNECTION, "templateID": "actual-template"}))
    gateway.create(api_headers={"Idempotency-Key": KEY, "X-Example": "retained"}, cpu=1, memory_size=2048)
    assert [action for action, _ in reads] == ["GetTemplate"]
    assert reads[0][1]["headers"] == {"x-example": "retained"}
    assert gateway.requests[0].headers["Idempotency-Key"] == KEY
    assert gateway.requests[0].headers["X-Example"] == "retained"


@pytest.mark.parametrize("status,code,hint,value,sid", [
    (400, "invalid_idempotency_key", None, "BAD-KEY", None),
    (409, "idempotency_in_progress", "true", KEY, None),
    (409, "idempotency_request_mismatch", "false", KEY, None),
    (422, "idempotency_outcome_unknown", "false", KEY, None),
    (429, "throttled", "true", KEY, None),
    (499, "cancelled", "false", KEY, "possible-instance"),
    (503, "unavailable", "true", KEY, None),
    (504, "create_outcome_unknown", None, KEY, "possible-instance"),
])
def test_status_hint_and_instance_identity_are_observable_without_a_sdk_retry(gateway, status, code, hint, value, sid):
    headers = {"x-request-id": "gateway-response", "retry-after": "0"}
    if hint is not None:
        headers["Should-Retry"] = hint
    body = {"code": status, "error_code": code, "message": "test error"}
    if sid is not None:
        body["sandboxID"] = sid
    gateway.replies.append(httpx.Response(status, json=body, headers=headers))
    with pytest.raises(CloudApiError) as failure:
        gateway.create(idempotency_key=value)
    error = failure.value
    assert (error.status_code, error.code, error.request_id) == (status, status, "gateway-response")
    assert error.error_code == code
    assert error.should_retry is (None if hint is None else hint == "true")
    assert getattr(error, "sandbox_id", UNSET) == (UNSET if sid is None else sid)
    assert len(gateway.requests) == 1 and gateway.requests[0].headers["Idempotency-Key"] == value


def test_read_timeout_leaves_any_retry_to_the_caller(gateway):
    gateway.replies.append(httpx.ReadTimeout("test timeout"))
    with pytest.raises(CloudApiError) as failure:
        gateway.create(idempotency_key=KEY)
    assert isinstance(failure.value.cause, httpx.ReadTimeout)
    assert failure.value.should_retry is None
    assert len(gateway.requests) == 1


@pytest.mark.parametrize("asynchronous", [False, True], ids=("sync", "async"))
@pytest.mark.parametrize("source", ["call", "api_client"])
def test_legacy_creation_header_stays_off_followup_gateway_and_pop_reads(asynchronous, source):
    requests = []

    def route(request):
        requests.append(request)
        if request.method == "POST":
            return httpx.Response(201, json=CONNECTION)
        if request.headers.get("x-acs-action") == "GetTeam":
            return httpx.Response(200, json={"team": {"teamID": TEAM_ID}})
        return httpx.Response(200, json={**CONNECTION, "state": "running"})

    endpoint = f"https://api.{DOMAIN}"
    headers = {"Idempotency-Key": KEY}
    transport = httpx.MockTransport(route)
    api = ApiClient(ConnectionConfig(api_url=endpoint), transport=transport,
                    headers=headers if source == "api_client" else None)
    credential = CredentialClient(Config(type="sts", access_key_id="test-id",
                                         access_key_secret="test-signing-key", security_token="test-session"))
    client = AgentSandbox(endpoint=endpoint, sandbox_endpoint=endpoint, api_client=api, credential=credential,
                          api_key="fixture-key", api_key_team_id=TEAM_ID)
    options = {"api_headers": headers} if source == "call" else {}
    if asynchronous:
        async def exercise():
            sb = await client.AsyncSandbox.create("actual-template", team_id=TEAM_ID, **options)
            assert (await sb.get_info()).sandbox_id == sb.sandbox_id
            assert (await client.AsyncTeam.get_info(TEAM_ID, **options)).team.team_id == TEAM_ID
            await api.aclose()

        asyncio.run(exercise())
    else:
        sb = client.Sandbox.create("actual-template", team_id=TEAM_ID, **options)
        assert sb.get_info().sandbox_id == sb.sandbox_id
        assert client.Team.get_info(TEAM_ID, **options).team.team_id == TEAM_ID
        api.close()
    assert len(requests) == 3
    assert requests[0].headers.get_list("Idempotency-Key") == [KEY]
    assert requests[1].url.path == "/sandboxes/instance-id"
    assert requests[2].headers["x-acs-action"] == "GetTeam"
    assert all("idempotency-key" not in request.headers for request in requests[1:])
