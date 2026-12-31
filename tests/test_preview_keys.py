"""Team-key selection calls the private signed POP reads and validates their responses."""

import asyncio
from collections import deque
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from runpy import run_path
from threading import Thread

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
    assert calls[1][2]["query"]["pageNumber"] == 2
    assert calls[2][2]["path"] == {"apiKeyID": "one"}
    assert value not in repr(calls)


@pytest.mark.parametrize("direction", ["sync", "async"])
@pytest.mark.parametrize("responses,expected", [
    ([page()], "No active"),
    ([page(row("a"), row("b")), {"apiKey": row("a")}, {"apiKey": row("b")}], "usable plaintext"),
    ([page(row(teamID="unrelated"))], "$.apiKey.teamID"),
    ([page(row(status="unknown"))], "No active"),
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
    if expected.startswith("$."):
        with pytest.raises(CloudResponseContractError) as error:
            resolve(PreviewTeamKeys(client), direction)
        assert error.value.field_path == expected
    else:
        with pytest.raises(PreviewTeamKeyError, match=expected) as error:
            resolve(PreviewTeamKeys(client), direction)
    assert "e2b_" not in str(error.value)
    assert all(action in {"ListApiKeys", "DescribeApiKey"} for _, action, _ in calls)


@pytest.mark.parametrize("stamp", ["2999-01-01T01:00:00.4Z", "2999-01-01t01:00:00.123456789z",
                                   "2999-01-01T10:00:00.12345+09:00"])
def test_valid_rfc3339_precision_on_all_supported_python_versions(stamp):
    client, _ = sdk(page(row(expireTime=stamp)), detail(expireTime=stamp))
    assert PreviewTeamKeys(client).get("team") == "e2b_local-test-only"


@pytest.mark.parametrize("direction", ["sync", "async"])
def test_empty_team_stays_read_only_across_calls(direction):
    requests = []

    def empty(request):
        requests.append((request.command, request.headers.get("x-acs-action")))
        return page()

    credential = CredentialClient(Config(type="access_key", access_key_id="fixture-id", access_key_secret="fixture-secret"))
    with local_origin(empty) as origin:
        client = AgentSandbox(endpoint=origin, sandbox_endpoint=origin, credential=credential, proxy="")
        for view in (client, client.with_options(request_timeout=2)):
            resource = view.Sandbox if direction == "sync" else view.AsyncSandbox
            with pytest.raises(PreviewTeamKeyError, match="No active Team API key"):
                result = resource.list(team_id="team").next_items()
                if direction == "async":
                    asyncio.run(result)
    assert requests == [("GET", "ListApiKeys")] * 2


def test_example_with_empty_key_looks_up_team_keys(monkeypatch):
    monkeypatch.setenv("SANDBOX_API_KEY", "")
    monkeypatch.setenv("E2B_API_URL", "http://127.0.0.1")
    example = run_path(str(Path(__file__).resolve().parents[1] / "examples" / "_config.py"))
    client = example["client_for_team"]("team", endpoint="http://127.0.0.1")
    empty_team, calls = sdk(page())
    client._transport = empty_team._transport

    with pytest.raises(PreviewTeamKeyError, match="No active Team API key"):
        client.Sandbox.list(team_id="team").next_items()
    assert [action for _, action, _ in calls] == ["ListApiKeys"]


@pytest.mark.parametrize("direction", ["sync", "async"])
def test_private_team_lookup_preserves_identity_and_rejects_foreign_detail(direction):
    item = {"teamID": "chosen", "teamName": "reports"}
    client, calls = sdk({"teams": [item], "pageNumber": 2, "pageSize": 100, "total": 101},
                        {"team": item}, {"team": {"teamID": "other"}, "requestId": "foreign"})
    keys = PreviewTeamKeys(client)
    page = keys.list_teams(page_number=2) if direction == "sync" else asyncio.run(keys.list_teams_async(page_number=2))
    assert page["teams"] == [item]

    def lookup():
        return keys.team("chosen") if direction == "sync" else asyncio.run(keys.team_async("chosen"))

    assert lookup() == item
    with pytest.raises(CloudResponseContractError) as caught:
        lookup()
    assert caught.value.request_id == "foreign"
    assert [action for _, action, _ in calls] == ["ListTeams", "GetTeam", "GetTeam"]
    assert calls[0][2]["query"]["pageNumber"] == 2
    assert calls[1][2]["path"] == {"teamID": "chosen"}


@pytest.mark.parametrize("direction", ["sync", "async"])
def test_per_call_timeout_reaches_each_pop_key_request(direction):
    client, calls = sdk(page(row()), detail())
    resolver = PreviewTeamKeys(client)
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
def test_timeout_and_credentials_reach_the_correct_http_transports(monkeypatch, direction):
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
            return page(row())
        assert action == "DescribeApiKey"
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
                              request_timeout=12)
        params = dict(team_id="team", request_timeout=2, api_headers={"X-Sandbox-Trace": "test"})
        if direction == "async":
            assert asyncio.run(client.AsyncSandbox.get_info("owned", **params)).state == "running"
        else:
            assert client.Sandbox.get_info("owned", **params).state == "running"
        ports = [httpx.URL(url).port for url in (pop_url, pop_url, sandbox_url)]
    assert wire == ["ListApiKeys", "DescribeApiKey", "current"]
    assert [port for port, _ in transported] == ports
    assert all(timeouts == dict.fromkeys(("read", "write", "connect", "pool"), 2)
               for _, timeouts in transported)


@pytest.mark.parametrize("first,second", [("sync", "async"), ("async", "sync")])
@pytest.mark.parametrize("fields", [{}, {"apiKeyMask": "e2b_loca****only"},
                                   {"apiKeyValue": "e2b_loca****only"}])
def test_selected_key_is_not_reused_after_masked_detail(first, second, fields):
    client, calls = sdk(page(row()), detail(), page(row()), {"apiKey": row(**fields)})
    resolver = PreviewTeamKeys(client)
    value = resolve(resolver, first)
    with pytest.raises(PreviewTeamKeyError, match="usable plaintext"):
        resolve(resolver, second)
    assert value not in repr(resolver)
    assert value not in repr(calls)
    assert [(mode, action) for mode, action, _ in calls] == [
        (first, "ListApiKeys"), (first, "DescribeApiKey"),
        (second, "ListApiKeys"), (second, "DescribeApiKey"),
    ]


@pytest.mark.parametrize("details,reason", [
    (row(apiKeyMask="e2b_diff****mask"), "usable plaintext"),
    (row(status="inactive"), "identity"),
    (row(expireTime="2000-01-01T00:00:00Z"), "identity"),
    (row(teamID="other"), "$.apiKey.teamID"),
    (row("replacement"), "$.apiKey.apiKeyID"),
])
def test_selected_key_still_requires_current_identity_and_status(details, reason):
    client, calls = sdk(page(row()), detail(), page(row()), {"apiKey": details})
    resolver = PreviewTeamKeys(client)
    resolver.get("team")
    if reason.startswith("$."):
        with pytest.raises(CloudResponseContractError) as error:
            asyncio.run(resolver.get_async("team"))
        assert error.value.field_path == reason
    else:
        with pytest.raises(PreviewTeamKeyError, match=reason):
            asyncio.run(resolver.get_async("team"))
    assert [a for _, a, _ in calls] == ["ListApiKeys", "DescribeApiKey", "ListApiKeys", "DescribeApiKey"]
    assert calls[-1][2]["path"] == {"apiKeyID": "one"}


@pytest.mark.parametrize("status", [403, 404])
def test_unreadable_selected_key_is_never_replaced(status):
    client, calls = sdk(page(row()), detail(), page(row()), CloudApiError(status_code=status, code="Unavailable"))
    resolver = PreviewTeamKeys(client)
    asyncio.run(resolver.get_async("team"))
    with pytest.raises(CloudApiError) as error:
        resolver.get("team")
    assert error.value.status_code == status
    assert [action for _, action, _ in calls] == ["ListApiKeys", "DescribeApiKey", "ListApiKeys", "DescribeApiKey"]


@pytest.mark.parametrize("direction", ["sync", "async"])
def test_selected_key_is_reselected_on_each_call(direction):
    client, calls = sdk(page(row()), detail(),
                        page(row()), detail(apiKeyValue="rotated-fixture"),
                        page(row("one"), row("two")),
                        detail(apiKeyID="one", apiKeyValue="e2b_demo****mask"),
                        detail(apiKeyID="two", apiKeyValue="fallback-second-fixture"),
                        page(row("two")), detail(apiKeyID="two", apiKeyValue="replacement-fixture"),
                        page())
    resolver = PreviewTeamKeys(client)
    assert resolve(resolver, direction) == "e2b_local-test-only"
    assert resolve(resolver, direction) == "rotated-fixture"
    assert resolve(resolver, direction) == "fallback-second-fixture"
    assert resolve(resolver, direction) == "replacement-fixture"
    with pytest.raises(PreviewTeamKeyError, match="No active Team API key"):
        resolve(resolver, direction)
    assert [action for _, action, _ in calls] == [
        "ListApiKeys", "DescribeApiKey", "ListApiKeys", "DescribeApiKey",
        "ListApiKeys", "DescribeApiKey", "DescribeApiKey",
        "ListApiKeys", "DescribeApiKey", "ListApiKeys"]


def test_selected_plaintext_cannot_substitute_for_another_key_lookup():
    client, _ = sdk(page(row()), detail(), page(row(teamID="other")), {"apiKey": row(teamID="other")},
                    page(row()), {"apiKey": row()})
    resolver = PreviewTeamKeys(client)
    resolver.get("team")
    with pytest.raises(PreviewTeamKeyError, match="usable plaintext"):
        resolver.get("other")
    with pytest.raises(PreviewTeamKeyError, match="usable plaintext"):
        PreviewTeamKeys(client).get("team")


def test_failed_discovery_preserves_the_service_error():
    denied = CloudApiError(status_code=403, code="Forbidden")
    client, calls = sdk(denied)
    resolver = PreviewTeamKeys(client)
    with pytest.raises(CloudApiError) as error:
        resolver.get("team")
    assert error.value.code == "Forbidden" and [a for _, a, _ in calls] == ["ListApiKeys"]


@pytest.mark.parametrize("direction", ["sync", "async"])
@pytest.mark.parametrize("failure", ["provider-error", "missing-signing-key"])
def test_failed_credentials_before_key_detail_allow_later_lookup(direction, failure):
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
            return page(row())
        return detail()

    with local_origin(pop) as url:
        client = AgentSandbox(endpoint=url, sandbox_endpoint=url, credential=Credential())
        resolver = PreviewTeamKeys(client)
        with pytest.raises(CredentialException if failure == "provider-error" else ValueError):
            resolve(resolver, direction)
        assert actions == ["ListApiKeys"]
        assert resolve(resolver, direction) == "e2b_local-test-only"
        assert resolve(resolver, direction) == "e2b_local-test-only"
    assert actions == ["ListApiKeys", "ListApiKeys", "DescribeApiKey", "ListApiKeys", "DescribeApiKey"]
