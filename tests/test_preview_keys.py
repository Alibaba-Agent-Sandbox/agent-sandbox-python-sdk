"""Team-key selection calls the bound public POP resources and validates their responses."""

import asyncio
from collections import deque
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from runpy import run_path
from threading import Event, Thread

import httpx
import pytest
from alibabacloud_credentials.client import Client as CredentialClient
from alibabacloud_credentials.exceptions import CredentialException
from alibabacloud_credentials.models import Config

from agent_sandbox_sdk import AgentSandbox, CloudApiError, CloudResponseContractError
from agent_sandbox_sdk._preview_keys import PreviewTeamKeyError, PreviewTeamKeys


def row(identity="one", **fields):
    return {"apiKeyID": identity, "teamID": "team", "status": "active", **fields}


def page(*items, number=1, total=None):
    return {"apiKeys": list(items), "pageNumber": number, "pageSize": 100,
            "total": len(items) if total is None else total}


def full_first_page(first):
    other_items = [row(f"inactive-{i}", status="inactive") for i in range(99)]
    return page(first, *other_items, total=101)


def detail(**changes):
    return {"apiKey": row(apiKeyMask="e2b_demo****mask", apiKeyValue="e2b_local-test-only") | changes}


def sdk(*responses):
    queue = deque(responses)
    calls = []

    class Transport:
        def send(self, direction, action, kwargs):
            calls.append((direction, action, kwargs))
            spec = queue.popleft()
            if callable(spec):
                spec = spec()
            if isinstance(spec, BaseException):
                raise spec
            return 200, {}, spec

        def request(self, action, **kwargs):
            return self.send("sync", action, kwargs)

        async def request_async(self, action, **kwargs):
            return self.send("async", action, kwargs)

    client = AgentSandbox(endpoint="http://127.0.0.1")
    client._transport = Transport()
    return client, calls


def resolve(resolver, direction):
    return resolver.get("team") if direction == "sync" else asyncio.run(resolver.get_async("team"))


@pytest.mark.parametrize("direction", ["sync", "async"])
def test_scoped_key_uses_all_pages_then_validates_detail(direction):
    client, calls = sdk(full_first_page(row("expired", expireTime="2000-01-01T00:00:00Z")),
                        page(row(), number=2, total=101), detail())
    value = resolve(PreviewTeamKeys(client), direction)
    assert value == "e2b_local-test-only"
    assert [(mode, action) for mode, action, _ in calls] == [
        (direction, "ListApiKeys"), (direction, "ListApiKeys"), (direction, "DescribeApiKey")]
    assert calls[0][2]["query"] == {"teamID": "team", "status": "active", "pageNumber": 1, "pageSize": 100}
    assert calls[1][2]["query"]["pageNumber"] == "2"
    assert calls[2][2]["path"] == {"apiKeyID": "one"}
    assert value not in repr(calls)


@pytest.mark.parametrize("direction", ["sync", "async"])
@pytest.mark.parametrize("responses,expected", [
    ([page()], "No active"),
    ([page(row("a"), row("b"))], "Multiple active"),
    ([page(row(teamID="unrelated"))], "$.apiKey.teamID"),
    ([page(row(status="unknown"))], "active"),
    ([page(row(expireTime="2027-01-01T00:00:00"))], "expiry"),
    ([page(row(expireTime="2027-01-01T00:00Z"))], "expiry"),
    ([page(row(expireTime="2027-01-01T00:00:00+00:60"))], "expiry"),
    ([page(row(expireTime="not-a-time"))], "expiry"),
    ([page(row(), number=2)], "changed or skipped"),
    ([page(row(), total=0)], "changed or skipped"),
    ([full_first_page(row("a", status="inactive")),
      page(row("a", status="inactive"), number=2, total=101)], "repeated"),
    ([full_first_page(row("a", status="inactive")),
      page(row(), row("late", status="inactive"), number=2, total=102)], "changed or skipped"),
    ([page(row()), detail(apiKeyValue="e2b_demo****mask")], "usable plaintext"),
    ([page(row()), detail(apiKeyValue="display", apiKeyMask="display")], "usable plaintext"),
    ([page(row()), detail(apiKeyValue="invalid\nheader")], "usable plaintext"),
    ([page(row()), detail(apiKeyValue="")], "usable plaintext"),
    ([page(row()), {"apiKey": row()}], "usable plaintext"),
    ([page(row()), detail(teamID="unrelated")], "$.apiKey.teamID"),
    ([page(row()), detail(apiKeyID="other")], "$.apiKey.apiKeyID"),
    ([page(row()), detail(status="inactive")], "identity"),
    ([page(row()), detail(expireTime="2000-01-01T00:00:00+00:00")], "identity"),
])
def test_unusable_or_ambiguous_keys_raise_without_mutation(direction, responses, expected):
    client, calls = sdk(*responses)
    # Even with permission to provision, invalid/masked/ambiguous existing keys
    # cannot trigger a reset, creation or a try at a different identity.
    allow_creation = expected != "No active"
    if expected.startswith("$."):
        with pytest.raises(CloudResponseContractError) as error:
            resolve(PreviewTeamKeys(client, create_if_missing=allow_creation), direction)
        assert error.value.field_path == expected
    else:
        with pytest.raises(PreviewTeamKeyError, match=expected) as error:
            resolve(PreviewTeamKeys(client, create_if_missing=allow_creation), direction)
    assert "e2b_" not in str(error.value)
    assert all(action in {"ListApiKeys", "DescribeApiKey"} for _, action, _ in calls)


@pytest.mark.parametrize("stamp", ["2999-01-01T01:00:00.4Z", "2999-01-01t01:00:00.123456789z",
                                   "2999-01-01T10:00:00.12345+09:00"])
def test_valid_rfc3339_precision_on_all_supported_python_versions(stamp):
    client, _ = sdk(page(row(expireTime=stamp)), detail(expireTime=stamp))
    assert PreviewTeamKeys(client).get("team") == "e2b_local-test-only"


@pytest.mark.parametrize("direction", ["sync", "async"])
def test_opt_in_create_only_with_confirmed_empty_list(direction):
    client, calls = sdk(page(), detail())
    resolver = PreviewTeamKeys(client, create_if_missing=True)
    assert resolve(resolver, direction) == "e2b_local-test-only"
    assert [a for _, a, _ in calls] == ["ListApiKeys", "CreateApiKey"]
    assert calls[-1][2]["body"] == {"teamID": "team", "apiKeyName": "agent-sandbox-sdk-preview"}


def test_example_with_empty_key_looks_up_team_keys(monkeypatch):
    monkeypatch.setenv("SANDBOX_API_KEY", "")
    monkeypatch.setenv("E2B_API_URL", "http://127.0.0.1")
    example = run_path(str(Path(__file__).resolve().parents[1] / "examples" / "_config.py"))
    client = example["client_for_team"]("team", endpoint="http://127.0.0.1")
    empty_team, calls = sdk(page())
    client.ApiKey = empty_team.ApiKey

    with pytest.raises(PreviewTeamKeyError, match="No active Team API key"):
        client.Sandbox.list(team_id="team").next_items()
    assert [action for _, action, _ in calls] == ["ListApiKeys"]


def test_lifecycle_example_stops_on_another_teams_create_receipt(monkeypatch):
    example = Path(__file__).resolve().parents[1] / "examples" / "team_key_lifecycle.py"
    run = run_path(str(example))["run"]
    client, calls = sdk(detail(teamID="other", apiKeyName="example"))
    monkeypatch.setitem(run.__globals__, "AgentSandbox", lambda **kwargs: client)

    with pytest.raises(CloudResponseContractError) as error:
        run("http://127.0.0.1", "team", "example")
    assert error.value.field_path == "$.apiKey.teamID"
    assert [action for _, action, _ in calls] == ["CreateApiKey"]


@pytest.mark.parametrize("direction", ["sync", "async"])
@pytest.mark.parametrize("create", [False, True])
def test_per_call_timeout_reaches_each_pop_key_request(direction, create):
    candidates = page() if create else page(row())
    client, calls = sdk(candidates, detail())
    resolver = PreviewTeamKeys(client, create_if_missing=create)
    if direction == "async":
        asyncio.run(resolver.get_async("team", request_timeout=0.25))
    else:
        resolver.get("team", request_timeout=0.25)
    assert [args["request_timeout"] for _, _, args in calls] == [0.25, 0.25]


@contextmanager
def local_origin(respond):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            self.rfile.read(int(self.headers.get("Content-Length", 0)))
            result = respond(self)
            status, payload = result if isinstance(result, tuple) else (200, result)
            body = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)

        do_POST = do_GET

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join()


@pytest.mark.parametrize("direction", ["sync", "async"])
@pytest.mark.parametrize("create", [False, True], ids=["existing-key", "opt-in-key"])
def test_timeout_and_credentials_reach_the_correct_http_transports(monkeypatch, direction, create):
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    transported = []
    wire = []

    def inspect(request):
        transported.append((request.url.port, dict(request.extensions["timeout"])))

    sync_send = httpx.HTTPTransport.handle_request
    async_send = httpx.AsyncHTTPTransport.handle_async_request

    def send(transport, request):
        inspect(request)
        return sync_send(transport, request)

    async def send_async(transport, request):
        inspect(request)
        return await async_send(transport, request)

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", send)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", send_async)

    def pop(request):
        action = request.headers["x-acs-action"]
        wire.append(action)
        assert request.headers["Authorization"].startswith("ACS3-HMAC-SHA256 ")
        assert request.headers.get("X-API-Key") is None
        assert request.headers.get("X-Sandbox-Trace") is None
        if action == "ListApiKeys":
            return page() if create else page(row())
        assert action == ("CreateApiKey" if create else "DescribeApiKey")
        return detail(apiKeyValue="opaque-fixture")

    def current(request):
        wire.append("current")
        assert request.path == "/sandboxes/owned"
        assert request.headers.get("Authorization") is None
        assert request.headers["X-API-Key"] == "opaque-fixture"
        assert request.headers["X-Sandbox-Trace"] == "test"
        return {"sandboxID": "owned", "state": "running"}

    credential = CredentialClient(Config(type="access_key", access_key_id="fixture-id", access_key_secret="fixture-secret"))
    with local_origin(pop) as pop_url, local_origin(current) as sandbox_url:
        client = AgentSandbox(endpoint=pop_url, sandbox_endpoint=sandbox_url, credential=credential,
                              request_timeout=12, create_api_key_if_missing=create)
        params = dict(team_id="team", request_timeout=2, api_headers={"X-Sandbox-Trace": "test"})
        if direction == "async":
            assert asyncio.run(client.AsyncSandbox.get_info("owned", **params)).state == "running"
        else:
            assert client.Sandbox.get_info("owned", **params).state == "running"
        ports = [httpx.URL(url).port for url in (pop_url, pop_url, sandbox_url)]
    assert wire == ["ListApiKeys", "CreateApiKey" if create else "DescribeApiKey", "current"]
    assert [port for port, _ in transported] == ports
    assert all(timeouts == dict.fromkeys(("read", "write", "connect", "pool"), 2)
               for _, timeouts in transported)


@pytest.mark.parametrize("first,second", [("sync", "async"), ("async", "sync")])
@pytest.mark.parametrize("fields", [{}, {"apiKeyMask": "e2b_loca****only"},
                                   {"apiKeyValue": "e2b_loca****only"}])
def test_created_key_is_not_reused_after_masked_detail(first, second, fields):
    client, calls = sdk(page(), detail(), page(row()), {"apiKey": row(**fields)})
    resolver = PreviewTeamKeys(client, create_if_missing=True)
    value = resolve(resolver, first)
    with pytest.raises(PreviewTeamKeyError, match="usable plaintext"):
        resolve(resolver, second)
    assert value not in repr(resolver)
    assert value not in repr(calls)
    assert [(mode, action) for mode, action, _ in calls] == [
        (first, "ListApiKeys"), (first, "CreateApiKey"),
        (second, "ListApiKeys"), (second, "DescribeApiKey"),
    ]


@pytest.mark.parametrize("details,reason", [
    (row(apiKeyMask="e2b_diff****mask"), "usable plaintext"),
    (row(status="inactive"), "identity"),
    (row(expireTime="2000-01-01T00:00:00Z"), "identity"),
    (row(teamID="other"), "$.apiKey.teamID"),
    (row("replacement"), "$.apiKey.apiKeyID"),
])
def test_created_key_still_requires_current_identity_and_status(details, reason):
    client, calls = sdk(page(), detail(), page(row()), {"apiKey": details})
    resolver = PreviewTeamKeys(client, create_if_missing=True)
    resolver.get("team")
    if reason.startswith("$."):
        with pytest.raises(CloudResponseContractError) as error:
            asyncio.run(resolver.get_async("team"))
        assert error.value.field_path == reason
    else:
        with pytest.raises(PreviewTeamKeyError, match=reason):
            asyncio.run(resolver.get_async("team"))
    assert [a for _, a, _ in calls] == ["ListApiKeys", "CreateApiKey", "ListApiKeys", "DescribeApiKey"]
    assert calls[-1][2]["path"] == {"apiKeyID": "one"}


@pytest.mark.parametrize("status", [403, 404])
def test_unreadable_owned_key_is_never_replaced(status):
    client, calls = sdk(page(), detail(), page(row()), CloudApiError(status_code=status, code="Unavailable"))
    resolver = PreviewTeamKeys(client, create_if_missing=True)
    asyncio.run(resolver.get_async("team"))
    with pytest.raises(CloudApiError) as error:
        resolver.get("team")
    assert error.value.status_code == status
    assert [action for _, action, _ in calls] == ["ListApiKeys", "CreateApiKey", "ListApiKeys", "DescribeApiKey"]


@pytest.mark.parametrize("direction", ["sync", "async"])
def test_created_key_is_reselected_on_each_call(direction):
    client, calls = sdk(page(), detail(),
                        page(row()), detail(apiKeyValue="rotated-fixture"),
                        page(row("one"), row("two")),
                        page(row("two")), detail(apiKeyID="two", apiKeyValue="replacement-fixture"),
                        page())
    resolver = PreviewTeamKeys(client, create_if_missing=True)
    assert resolve(resolver, direction) == "e2b_local-test-only"
    assert resolve(resolver, direction) == "rotated-fixture"
    with pytest.raises(PreviewTeamKeyError, match="Multiple active"):
        resolve(resolver, direction)
    assert resolve(resolver, direction) == "replacement-fixture"
    with pytest.raises(PreviewTeamKeyError, match="already requested"):
        resolve(resolver, direction)
    assert [action for _, action, _ in calls] == [
        "ListApiKeys", "CreateApiKey", "ListApiKeys", "DescribeApiKey", "ListApiKeys",
        "ListApiKeys", "DescribeApiKey", "ListApiKeys"]


def test_created_plaintext_cannot_substitute_for_another_key_lookup():
    client, _ = sdk(page(), detail(), page(row(teamID="other")), {"apiKey": row(teamID="other")},
                    page(row()), {"apiKey": row()})
    resolver = PreviewTeamKeys(client, create_if_missing=True)
    resolver.get("team")
    with pytest.raises(PreviewTeamKeyError, match="usable plaintext"):
        resolver.get("other")
    with pytest.raises(PreviewTeamKeyError, match="usable plaintext"):
        PreviewTeamKeys(client).get("team")


def test_failed_discovery_never_provisions_and_uncertain_create_is_not_replayed():
    denied = CloudApiError(status_code=403, code="Forbidden")
    client, calls = sdk(denied)
    resolver = PreviewTeamKeys(client, create_if_missing=True)
    with pytest.raises(CloudApiError) as error:
        resolver.get("team")
    assert error.value.code == "Forbidden" and [a for _, a, _ in calls] == ["ListApiKeys"]

    client, calls = sdk(page(), TimeoutError(), page())
    resolver = PreviewTeamKeys(client, create_if_missing=True)
    with pytest.raises(TimeoutError):
        resolver.get("team")
    with pytest.raises(PreviewTeamKeyError, match="already requested"):
        asyncio.run(resolver.get_async("team"))
    assert [a for _, a, _ in calls] == ["ListApiKeys", "CreateApiKey", "ListApiKeys"]


def test_sync_and_async_provisioning_on_one_client_do_not_create_twice():
    entered = Event()
    release = Event()
    outcomes = []

    def delayed():
        entered.set()
        assert release.wait(5)
        return detail()

    client, calls = sdk(page(), delayed, CredentialException("second caller lacks credentials"), page())
    resolver = PreviewTeamKeys(client, create_if_missing=True)
    worker = Thread(target=lambda: outcomes.append(resolver.get("team")))
    worker.start()
    try:
        assert entered.wait(5)
        with pytest.raises(CredentialException):
            asyncio.run(resolver.get_async("team"))
        with pytest.raises(PreviewTeamKeyError, match="already requested"):
            asyncio.run(resolver.get_async("team"))
    finally:
        release.set()
        worker.join(5)
    assert outcomes == ["e2b_local-test-only"]
    assert [a for _, a, _ in calls].count("CreateApiKey") == 1


@pytest.mark.parametrize("direction", ["sync", "async"])
@pytest.mark.parametrize("failure", ["provider-error", "missing-signing-key"])
def test_failed_credentials_before_key_create_allow_one_later_create(direction, failure):
    actions = []
    attempts = 0
    valid = CredentialClient(Config(type="access_key", access_key_id="fixture-id", access_key_secret="fixture-secret"))

    class Credential:
        def get_credential(self):
            nonlocal attempts
            attempts += 1
            if attempts == 2:
                if failure == "missing-signing-key":
                    return None
                raise CredentialException("temporarily unavailable")
            return valid.get_credential()

        async def get_credential_async(self):
            return self.get_credential()

    def pop(request):
        action = request.headers["x-acs-action"]
        actions.append(action)
        if action == "ListApiKeys":
            return page(row()) if "CreateApiKey" in actions else page()
        return detail()

    with local_origin(pop) as url:
        client = AgentSandbox(endpoint=url, sandbox_endpoint=url, credential=Credential())
        resolver = PreviewTeamKeys(client, create_if_missing=True)
        with pytest.raises(CredentialException if failure == "provider-error" else ValueError):
            resolve(resolver, direction)
        assert actions == ["ListApiKeys"]
        assert resolve(resolver, direction) == "e2b_local-test-only"
        assert resolve(resolver, direction) == "e2b_local-test-only"
    assert actions == ["ListApiKeys", "ListApiKeys", "CreateApiKey", "ListApiKeys", "DescribeApiKey"]


def test_after_send_credential_error_cannot_release_creation_claim():
    client, calls = sdk(page(), CredentialException("unknown write result"), page())
    resolver = PreviewTeamKeys(client, create_if_missing=True)
    with pytest.raises(CredentialException):
        resolver.get("team")
    with pytest.raises(PreviewTeamKeyError, match="already requested"):
        asyncio.run(resolver.get_async("team"))
    assert [a for _, a, _ in calls] == ["ListApiKeys", "CreateApiKey", "ListApiKeys"]


def test_cancelled_key_creation_releases_only_an_unsubmitted_claim(monkeypatch):
    valid = CredentialClient(Config(type="access_key", access_key_id="test-id", access_key_secret="test-secret"))

    async def run(after_send):
        entered = asyncio.Event()
        actions = []
        creds_calls = 0

        class Credential:
            async def get_credential_async(self):
                nonlocal creds_calls
                creds_calls += 1
                if creds_calls == 2 and not after_send:
                    entered.set()
                    await asyncio.Future()
                return valid.get_credential()

        async def send(client, request):
            action = request.headers["x-acs-action"]
            actions.append(action)
            if after_send and action == "CreateApiKey":
                entered.set()
                await asyncio.Future()
            response = page() if action == "ListApiKeys" else detail()
            return httpx.Response(200, json=response, request=request)

        monkeypatch.setattr(httpx.AsyncClient, "send", send)
        client = AgentSandbox(endpoint="http://127.0.0.1", credential=Credential())
        resolver = PreviewTeamKeys(client, create_if_missing=True)
        task = asyncio.create_task(resolver.get_async("team"))
        await asyncio.wait_for(entered.wait(), 2)
        task.cancel("cancelled by caller")
        with pytest.raises(asyncio.CancelledError):
            await task
        assert task.cancelled()
        if after_send:
            with pytest.raises(PreviewTeamKeyError, match="already requested"):
                await resolver.get_async("team")
            assert actions == ["ListApiKeys", "CreateApiKey", "ListApiKeys"]
        else:
            assert await resolver.get_async("team") == "e2b_local-test-only"
            assert actions == ["ListApiKeys", "ListApiKeys", "CreateApiKey"]

    for after_send in (False, True):
        asyncio.run(run(after_send))

@pytest.mark.parametrize("direction", ["sync", "async"])
def test_nested_credential_failure_after_key_submission_keeps_claim(monkeypatch, direction):
    normal = CredentialClient(Config(type="access_key", access_key_id="test-id", access_key_secret="test-secret"))
    class Unavailable:
        def get_credential(self):
            raise CredentialException("unavailable")

        async def get_credential_async(self):
            return self.get_credential()

    other = AgentSandbox(endpoint="http://127.0.0.1", credential=Unavailable())
    client = AgentSandbox(endpoint="http://127.0.0.1", credential=normal)
    resolver = PreviewTeamKeys(client, create_if_missing=True)
    actions = []

    def response(request):
        actions.append(request.headers["x-acs-action"])
        return httpx.Response(200, json=page(), request=request)

    def send(_, request):
        result = response(request)
        if actions[-1] == "CreateApiKey":
            other.ApiKey.create(team_id="test")
        return result

    async def send_async(_, request):
        result = response(request)
        if actions[-1] == "CreateApiKey":
            await other.AsyncApiKey.create(team_id="test")
        return result

    monkeypatch.setattr(httpx.Client, "send", send)
    monkeypatch.setattr(httpx.AsyncClient, "send", send_async)
    with pytest.raises(CredentialException):
        resolve(resolver, direction)
    with pytest.raises(PreviewTeamKeyError, match="already requested"):
        resolve(resolver, direction)
    assert actions == ["ListApiKeys", "CreateApiKey", "ListApiKeys"]
