"""Exercise the public client and instance views across real local HTTP connections."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import inspect
import json
import logging
from threading import Thread
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from alibabacloud_credentials.client import Client as CredentialClient
from alibabacloud_credentials.models import Config

from agent_sandbox_sdk import AgentSandbox, ApiClient, CloudApiError, ConnectionConfig, PreviewUnsupportedError


def credential(name):
    return CredentialClient(Config(type="access_key", access_key_id=name, access_key_secret="signing-fixture"))


@contextmanager
def listener(respond):
    calls = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def request(self):
            self.rfile.read(int(self.headers.get("Content-Length", 0)))
            calls.append((self.command, self.path, self.headers))
            status, headers, body = respond(self.command, self.path, self.headers, len(calls))
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("X-Acs-Request-Id", f"request-{len(calls)}")
            for key, value in headers.items():
                self.send_header(key, value)
            self.end_headers()
            if body is not None:
                self.wfile.write(json.dumps(body).encode())

        do_GET = do_POST = do_DELETE = request

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        worker = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}", calls
        finally:
            server.shutdown()
            worker.join()


def run(value):
    return asyncio.run(value) if inspect.isawaitable(value) else value


def error_response(*args):
    return 403, {}, {"code": "Denied", "message": "fixture"}


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_signed_pagers_keep_independent_views_and_precedence(asynchronous):
    def respond(method, path, headers, count):
        page = int(parse_qs(urlsplit(path).query).get("pageNumber", ["1"])[0])
        return 200, {}, {"pageNumber": page, "pageSize": 1, "total": 2,
                         "teams": [{"teamID": str(page), "teamName": headers["X-View"]}]}

    with listener(respond) as (origin, calls):
        base = AgentSandbox(api_url=origin, credential=credential("root-id"), api_headers={"X-View": "root"})
        names = ["one", "two"]
        headers = [{"X-View": name} for name in names]
        views = [base.with_options(api_headers=h) for h in headers]
        headers[0]["X-View"] = "edited-after-binding"
        pagers = [(v.AsyncTeam if asynchronous else v.Team).list(max_results=1, api_headers={"X-Once": n})
                  for v, n in zip(views, names)]
        async def both():
            return await asyncio.gather(*(p.next_items() for p in pagers))
        for page in (1, 2):
            if asynchronous:
                result = asyncio.run(both())
            else:
                with ThreadPoolExecutor() as pool:
                    result = list(pool.map(lambda p: p.next_items(), pagers))
            assert [(items[0].team_id, items[0].name) for items in result] == [(str(page), n) for n in names]
        family = base.AsyncTeam if asynchronous else base.Team
        assert run(family.list(max_results=1).next_items())[0].name == "root"
        assert [parse_qs(urlsplit(path).query).get("pageNumber") for _, path, _ in calls] == [
            None, None, ["2"], ["2"], None]
        assert all(h["X-Once"] == h["X-View"] and "root-id" in h["Authorization"] for _, _, h in calls[:-1])
        assert calls[-1][2]["X-Once"] is None


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_signed_reads_retry_but_writes_or_expired_waits_do_not(asynchronous, caplog):
    def respond(method, path, headers, count):
        kind = headers["X-Case"]
        if kind == "read" and count == 2:
            return error_response()
        return 429, {"Retry-After": "9" if kind == "deadline" else "0"}, {"message": "busy"}

    with listener(respond) as (origin, calls):
        sdk = AgentSandbox(api_url=origin, credential=credential("ident"), retries=3, debug=True)
        with caplog.at_level(logging.WARNING):
            for kind, copies, status in (("read", 2, 403), ("disabled", 1, 429), ("deadline", 1, 429), ("write", 1, 429)):
                scoped = sdk.with_options(request_timeout=.2, api_headers={"X-Case": kind},
                                          retries=0 if kind == "disabled" else None, debug=kind != "disabled")
                family = scoped.AsyncTeam if asynchronous else scoped.Team
                start = len(calls)
                with pytest.raises(CloudApiError) as fail:
                    if kind == "write":
                        run(family.create(name="private-value"))
                    else:
                        run(family.get_info("private-value"))
                assert (len(calls) - start, fail.value.status_code) == (copies, status)
                assert fail.value.request_id == f"request-{len(calls)}"
        messages = [record.getMessage() for record in caplog.records if record.name == "agent_sandbox_sdk.http"]
        assert len(messages) == 4
        assert all("private-value" not in m and "ident" not in m and "127.0.0.1" in m for m in messages)


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_origin_changes_bind_new_auth_and_isolate_previous_session(asynchronous):
    with listener(error_response) as (first, original), listener(error_response) as (second, foreign):
        transport = ApiClient(ConnectionConfig(api_url=first)).with_cookies({"session": "initial"})
        one, two = credential("first-id"), credential("second-id")
        base = AgentSandbox(api_url=first, sandbox_endpoint=first, credential=one, api_key="team-one",
                            api_key_team_id="t", api_headers={"X-Origin": "initial"}, api_client=transport)
        try:
            with pytest.raises(ValueError, match="credential"):
                base.with_options(api_url=second)
            with pytest.raises(ValueError, match="Team"):
                base.with_options(sandbox_endpoint=second)
            other = base.with_options(api_url=second, credential=two)
            new_key = base.with_options(api_url=second, sandbox_endpoint=second,
                                        api_key="team-two", api_key_team_id="t")
            for view, sandbox in [(base, False), (other, False), (new_key, True)]:
                with pytest.raises(CloudApiError):
                    if sandbox:
                        family = view.AsyncSandbox if asynchronous else view.Sandbox
                        run(family.get_info("id", team_id="t"))
                    else:
                        family = view.AsyncTeam if asynchronous else view.Team
                        run(family.get_info("id"))
        finally:
            run(transport.aclose()) if asynchronous else transport.close()
        assert len(original) == 1 and len(foreign) == 2
        assert original[0][2]["Cookie"] == "session=initial"
        assert "first-id" in original[0][2]["Authorization"]
        assert all(h["Cookie"] is None and h["X-Origin"] is None for _, _, h in foreign)
        assert "second-id" in foreign[0][2]["Authorization"] and foreign[0][2]["X-API-Key"] is None
        assert foreign[1][2]["Authorization"] is None and foreign[1][2]["X-API-Key"] == "team-two"
        assert not base.with_options(credential=two)._current_sandboxes._key
        assert new_key.with_options()._use_team_key_resources and not base._use_team_key_resources
        assert not new_key.with_options(credential=two)._use_team_key_resources
        for limited in (new_key, new_key.with_options(request_timeout=1)):
            family = limited.AsyncTeam if asynchronous else limited.Team
            with pytest.raises(ValueError, match="requires RAM credentials"):
                run(family.list().next_items())
        assert len(original) == 1 and len(foreign) == 2


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize("switch", ["pop", "legacy-pop", "gateway"])
def test_official_same_region_private_view_uses_selected_gateway_and_new_ram(asynchronous, switch, monkeypatch):
    public_pop = "sandbox.cn-hangzhou.aliyuncs.com"
    private_pop = ("sandbox.cn-hangzhou-vpc.aliyuncs.com" if switch == "legacy-pop"
                   else "sandbox-vpc.cn-hangzhou.aliyuncs.com")
    public_gateway = "https://api.cn-hangzhou.e2b.fc.aliyuncs.com"
    private_gateway = "https://api.cn-hangzhou-vpc.sandbox.aliyuncs.com"
    original_gateway = public_gateway if switch == "gateway" else private_gateway
    captures = []
    row = {"apiKeyID": "active", "teamID": "test", "status": "active"}

    def reply(self, request, **kwargs):
        captures.append(request)
        action = request.headers.get("x-acs-action")
        if action == "ListApiKeys":
            return httpx.Response(200, json={"apiKeys": [row], "pageNumber": 1, "pageSize": 100, "total": 1}, request=request)
        if action == "DescribeApiKey":
            return httpx.Response(200, json={"apiKey": {**row, "apiKeyValue": "resolved-key"}}, request=request)
        return httpx.Response(200, json={"sandboxID": "s", "state": "running", "teamID": "test"}, request=request)

    async def reply_async(self, request, **kwargs):
        return reply(self, request, **kwargs)

    monkeypatch.setattr(httpx.AsyncClient if asynchronous else httpx.Client, "send", reply_async if asynchronous else reply)
    api = ApiClient(ConnectionConfig(api_url=original_gateway), cookies={"session": "original"})
    base = AgentSandbox(endpoint=public_pop, sandbox_endpoint=original_gateway, api_client=api,
                        credential=credential("old-ram"), api_key="old-static", api_key_team_id="test",
                        api_headers={"X-Caller": "initial"})
    chosen = {"sandbox_endpoint": private_gateway} if switch == "gateway" else {"api_url": private_pop}
    view = base.with_options(credential=credential("new-ram"), **chosen)
    try:
        for client in (base, view):
            service = client.AsyncSandbox if asynchronous else client.Sandbox
            assert run(service.get_info("s", team_id="test")).state == "running"
        with pytest.raises(ValueError, match="Team API key"):
            base.with_options(sandbox_endpoint="https://api.custom.example", credential=credential("third-ram"))
        with pytest.raises(ValueError, match="Team API key"):
            base.with_options(api_url="sandbox.cn-beijing.aliyuncs.com", credential=credential("third-ram"),
                              sandbox_endpoint="https://api.cn-beijing-vpc.sandbox.aliyuncs.com")
    finally:
        run(api.aclose()) if asynchronous else api.close()

    original, lookup, describe, selected = captures
    assert str(original.url) == original_gateway + "/sandboxes/s"
    assert original.headers["Cookie"] == "session=original" and original.headers["X-API-Key"] == "old-static"
    assert original.headers["X-Caller"] == "initial"
    assert [request.url.host for request in (lookup, describe)] == [public_pop if switch == "gateway" else private_pop] * 2
    assert [request.headers["X-Acs-Action"] for request in (lookup, describe)] == ["ListApiKeys", "DescribeApiKey"]
    assert all("new-ram" in request.headers["Authorization"] for request in (lookup, describe))
    assert str(selected.url) == private_gateway + "/sandboxes/s" and selected.headers["X-API-Key"] == "resolved-key"
    assert all("Cookie" not in request.headers and "X-Caller" not in request.headers for request in captures[1:])


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize("change", ["pop-only", "gateway-only"])
def test_scoped_control_endpoints_can_change_independently(asynchronous, change, monkeypatch):
    public_pop = "sandbox.cn-hangzhou.aliyuncs.com"
    private_pop = "sandbox-vpc.cn-hangzhou.aliyuncs.com"
    private_gateway = "https://api.cn-hangzhou-vpc.sandbox.aliyuncs.com"
    custom_gateway = "https://api.team-gateway.example"
    captures = []
    row = {"apiKeyID": "active", "teamID": "test", "status": "active"}

    def reply(self, request, **kwargs):
        captures.append(request)
        action = request.headers.get("x-acs-action")
        if action == "ListApiKeys":
            body = {"apiKeys": [row], "pageNumber": 1, "pageSize": 100, "total": 1}
        elif action == "DescribeApiKey":
            body = {"apiKey": {**row, "apiKeyValue": "resolved-key"}}
        else:
            body = {"sandboxID": "s", "state": "running", "teamID": "test"}
        return httpx.Response(200, json=body, request=request)

    async def reply_async(self, request, **kwargs):
        return reply(self, request, **kwargs)

    monkeypatch.setattr(httpx.AsyncClient if asynchronous else httpx.Client, "send", reply_async if asynchronous else reply)
    ram = credential("ram")
    if change == "pop-only":
        base = AgentSandbox(endpoint=private_pop, sandbox_endpoint=custom_gateway, credential=ram,
                            api_headers={"X-Caller": "initial"})
        view = base.with_options(api_url=public_pop, credential=ram)
        expected_gateway = custom_gateway
        default = AgentSandbox(endpoint=public_pop, sandbox_endpoint="https://api.cn-hangzhou.e2b.fc.aliyuncs.com/",
                               credential=ram)
        private = default.with_options(api_url=private_pop, credential=ram)
        resource = private.AsyncSandbox if asynchronous else private.Sandbox
        with pytest.raises(PreviewUnsupportedError, match="set sandbox_endpoint"):
            run(resource.get_info("s", team_id="test"))
        assert not captures
    else:
        base = AgentSandbox(endpoint=public_pop, credential=ram, api_headers={"X-Caller": "initial"})
        view = base.with_options(sandbox_endpoint=private_gateway)
        expected_gateway = private_gateway
        key_view = base.with_options(api_key="old-static", api_key_team_id="test")
        with pytest.raises(ValueError, match="Team API key"):
            key_view.with_options(sandbox_endpoint=private_gateway)
    resource = view.AsyncSandbox if asynchronous else view.Sandbox
    assert run(resource.get_info("s", team_id="test")).state == "running"
    lookup, describe, selected = captures
    assert [request.url.host for request in (lookup, describe)] == [public_pop, public_pop]
    assert [request.headers["X-Acs-Action"] for request in (lookup, describe)] == ["ListApiKeys", "DescribeApiKey"]
    assert all("ram" in request.headers["Authorization"] and "X-API-Key" not in request.headers
               for request in (lookup, describe))
    assert str(selected.url) == expected_gateway + "/sandboxes/s"
    assert selected.headers["X-API-Key"] == "resolved-key"
    assert all("X-Caller" not in request.headers for request in captures)


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_cloud_and_bound_envd_and_metrics_bypass_proxy(asynchronous, monkeypatch, caplog):
    def respond(method, path, headers, count):
        if path.endswith("/connect"):
            return 200, {}, {"sandboxID": "instance", "teamID": "t", "domain": "example.test",
                             "envdVersion": "0.6.1", "envdAccessToken": "instance-secret"}
        if path == "/health":
            return 204, {}, None
        if path.endswith("/metrics"):
            return 200, {}, []
        if path.endswith("/List"):
            return 200, {"Content-Type": "application/json"}, {"processes": []}
        return 200, {}, {"sandboxID": "instance", "teamID": "t", "state": "running"}

    with listener(respond) as (origin, calls), listener(error_response) as (proxy, proxy_calls):
        for key in ("HTTP_PROXY", "http_proxy", "ALL_PROXY", "all_proxy"):
            monkeypatch.setenv(key, proxy)
        for key in ("NO_PROXY", "no_proxy"):
            monkeypatch.setenv(key, "")
        sdk = AgentSandbox(api_url=origin, sandbox_endpoint=origin, api_key="team-secret", api_key_team_id="t")
        view = sdk.with_options(proxy="", debug=True)
        family = view.AsyncSandbox if asynchronous else view.Sandbox
        handle = run(family.connect("instance", team_id="t", envd_url=origin, api_headers={"X-Instance": "original"}))
        with caplog.at_level(logging.WARNING):
            scoped = handle.with_options(api_headers={"X-Once": "yes"})
            assert run(scoped.get_info()).state == "running"
            assert run(scoped.is_running())
            assert run(scoped.commands.list()) == []
            assert run(scoped.get_metrics()) == []
            assert run(handle.get_info()).state == "running"
            assert run(scoped.get_metrics(debug=True)) == []
        assert not proxy_calls and len(calls) == 6
        assert calls[1][2]["X-Once"] == "yes" and calls[1][2]["X-Instance"] == "original"
        assert calls[-1][2]["X-Once"] is None
        assert calls[2][2]["X-Access-Token"] == "instance-secret" and calls[2][2]["X-API-Key"] is None
        assert calls[3][2]["X-Access-Token"] == "instance-secret" and calls[4][2]["X-API-Key"] == "team-secret"
        logs = [r.getMessage() for r in caplog.records if r.name == "agent_sandbox_sdk.http"]
        assert len(logs) == 6 and all("secret" not in line and "/health" not in line for line in logs)
        with pytest.raises(ValueError, match="sandbox ID"):
            handle.with_options(sandbox_endpoint=proxy, api_key="another", api_key_team_id="t")
        with pytest.raises(ValueError, match="Team"):
            handle.with_options(api_key="another", api_key_team_id="other")


def test_derived_standard_gateway_and_domain_and_invalid_combinations():
    base = AgentSandbox(api_url="sandbox.cn-hangzhou.aliyuncs.com", credential=credential("old"),
                        api_key="team-secret", api_key_team_id="team")
    other = base.with_options(api_url="sandbox.ap-southeast-1.aliyuncs.com", credential=credential("new"))
    assert other._current_sandboxes.endpoint.host == "api.ap-southeast-1.e2b.fc.aliyuncs.com"
    assert other._current_sandboxes._key is None
    region_key = base.with_options(api_url="sandbox.ap-southeast-1.aliyuncs.com",
                                   api_key="region-key", api_key_team_id="other")
    assert region_key._current_sandboxes.endpoint == other._current_sandboxes.endpoint
    assert region_key._current_sandboxes._key == "region-key" and region_key._use_team_key_resources
    with pytest.raises(ValueError, match="sandbox_endpoint"):
        base.with_options(api_url="custom.example", api_key="region-key", api_key_team_id="other")
    view = base.with_options(domain="custom.example", api_key="custom-key", api_key_team_id="team")
    assert view._current_sandboxes.endpoint.host == "api.custom.example"
    with pytest.raises(ValueError, match="same gateway"):
        base.with_options(sandbox_endpoint="https://a.example", domain="b.example")
    with pytest.raises(ValueError, match="same POP origin"):
        AgentSandbox(endpoint="old.example", api_url="new.example")


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_numeric_retry_option_is_the_entire_template_read_budget(asynchronous):
    def reply(method, path, headers, count):
        return 429, {"Retry-After": "0"}, {"message": "busy"}
    with listener(reply) as (origin, calls):
        base = AgentSandbox(api_url=origin, credential=credential("root"))
        for limit in (0, 2):
            view = base.with_options(retries=limit, request_timeout=.8)
            resource = view.AsyncTemplate if asynchronous else view.Template
            count = len(calls)
            with pytest.raises(CloudApiError) as error:
                run(resource.list(team_id="t").next_items())
            assert error.value.status_code == 429 and len(calls) - count == limit + 1


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_custom_http_timeout_limits_a_throttle_wait_and_proxy_view_keeps_session(asynchronous):
    import httpx

    def reply(method, path, headers, count):
        if count == 1:
            return 429, {"Retry-After": "1", "Set-Cookie": "continued=yes; Path=/"}, {"message": "busy"}
        return error_response()
    with listener(reply) as (origin, calls):
        http = ApiClient(ConnectionConfig(api_url=origin), timeout=httpx.Timeout(.04))
        base = AgentSandbox(api_url=origin, credential=credential("user"), api_client=http)
        view = base.with_options(proxy="", retries=3)
        try:
            family = view.AsyncTeam if asynchronous else view.Team
            for status in (429, 403):
                with pytest.raises(CloudApiError) as fail:
                    run(family.get_info("team"))
                assert fail.value.status_code == status
        finally:
            if asynchronous:
                run(http.aclose())
            else:
                http.close()
        assert len(calls) == 2 and calls[1][2]["Cookie"] == "continued=yes"


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize("source", ["with-envd", "control", "receipt"])
def test_bound_metrics_read_only_ram_lookup_never_creates_or_crosses_origins(asynchronous, monkeypatch, source):
    for key in ("E2B_API_KEY", "E2B_DOMAIN", "E2B_API_URL"):
        monkeypatch.delenv(key, raising=False)
    row = {"apiKeyID": "kid", "teamID": "t", "status": "active"}
    items = [row]
    def pop(method, path, headers, count):
        action = headers["X-Acs-Action"]
        assert method == "GET" and headers["Authorization"] and headers["X-API-Key"] is None
        if action == "ListApiKeys":
            return 200, {}, {"apiKeys": items, "pageNumber": 1, "pageSize": 100, "total": len(items)}
        assert action == "DescribeApiKey"
        return 200, {}, {"apiKey": {**row, "apiKeyValue": "e2b_readonly-fixture"}}

    def current(method, path, headers, count):
        assert headers["X-API-Key"] == "e2b_readonly-fixture" and headers["Authorization"] is None
        if path.endswith("/metrics"):
            return 200, {}, []
        return 200, {}, {"sandboxID": "s", "teamID": "t", "state": "running", "domain": "e.test",
                         "envdVersion": "0.6.1", "envdAccessToken": "token"}

    with listener(pop) as (native, signed), listener(current) as (gateway, keyed), listener(error_response) as (other, foreign):
        sdk = AgentSandbox(api_url=native, sandbox_endpoint=gateway, credential=credential("ram"),
                           proxy="")
        family = sdk.AsyncSandbox if asynchronous else sdk.Sandbox
        handle = run(family.connect("s", team_id="t", envd_url=gateway if source == "with-envd" else None))
        if source == "receipt":
            handle = family(connection=handle.result, envd_version="0.6.1")
        assert run(handle.get_metrics()) == []
        assert [h["X-Acs-Action"] for _, _, h in signed] == ["ListApiKeys", "DescribeApiKey"] * 2
        assert len(keyed) == 2
        items.clear()
        with pytest.raises(ValueError, match="No active Team API key"):
            run(handle.get_metrics())
        assert signed[-1][2]["X-Acs-Action"] == "ListApiKeys" and len(signed) == 5
        with pytest.raises(ValueError, match="Team API key"):
            run(family.get_metrics("s"))
        with pytest.raises(ValueError, match="Team API key"):
            run(handle.get_metrics(api_url=other))
        assert not foreign and len(signed) == 5 and len(keyed) == 2


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_unknown_write_outcome_does_not_replay_on_a_proxy(asynchronous):
    import time
    posted = []
    def delay(method, path, headers, count):
        posted.append(method)
        time.sleep(.12)
        return 204, {}, None

    with listener(delay) as (proxy, _):
        sdk = AgentSandbox(api_url="https://sandbox.example.test", credential=credential("caller"))
        # A plaintext loopback POP exercises forward proxy delivery without a TLS tunnel.
        sdk = sdk.with_options(api_url="http://127.0.0.1:1", credential=credential("fresh"),
                               proxy=proxy, retries=3, request_timeout=.03)
        family = sdk.AsyncTeam if asynchronous else sdk.Team
        with pytest.raises(CloudApiError) as error:
            run(family.create(name="unknown-outcome"))
        assert error.value.cause is not None and posted == ["POST"]


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_explicit_default_data_origin_precedence_and_instance_tokens(asynchronous, monkeypatch):
    def control(method, path, headers, count):
        instance = path.split("/")[-2]
        return 200, {}, {"sandboxID": instance, "templateID": "fixture", "domain": "test.example",
                         "envdAccessToken": "token-" + instance, "envdVersion": "0.6.1"}

    def healthy(method, path, headers, count):
        return 204, {}, None

    with listener(control) as (gateway, calls), listener(healthy) as (first, a), listener(healthy) as (second, b):
        monkeypatch.setenv("E2B_SANDBOX_URL", second)
        opts = dict(endpoint=gateway, sandbox_endpoint=gateway, api_key="team-key", api_key_team_id="t")
        # A control-only helper inherits upstream ambient settings for its own uses.
        # The root SDK only trusts an explicitly supplied data origin.
        ambient = AgentSandbox(**opts, api_client=ApiClient(ConnectionConfig(api_url=gateway)))
        from agent_sandbox_sdk import DataConnectionUnavailable
        method = ambient.AsyncSandbox if asynchronous else ambient.Sandbox
        with pytest.raises(DataConnectionUnavailable):
            _ = run(method.connect("instance-a", team_id="t")).envd_api_url

        config = ConnectionConfig(api_url=gateway, sandbox_url=first)
        root = AgentSandbox(**opts, api_client=ApiClient(config))
        direct = AgentSandbox(**opts, sandbox_url=first)
        for base in (direct, root):
            for client, ident, expect, overrides in (
                (base, "instance-a", first, {}),
                (base.with_options(request_timeout=3), "instance-b", first, {}),
                (base.with_options(sandbox_url=second), "instance-a", second, {}),
                (base, "instance-b", second, {"envd_url": second, "envd_direct_url": second}),
            ):
                method = client.AsyncSandbox if asynchronous else client.Sandbox
                sb = run(method.connect(ident, team_id="t", **overrides))
                cleared = sb.with_options(sandbox_url="")
                with pytest.raises(DataConnectionUnavailable):
                    run(cleared.is_running())
                with pytest.raises(DataConnectionUnavailable):
                    cleared.download_url("/file")
                assert (sb.envd_api_url, sb.envd_direct_url) == (expect, expect)
                assert run(sb.is_running())
            reset_client = base.with_options(sandbox_url="").with_options(request_timeout=3)
            method = reset_client.AsyncSandbox if asynchronous else reset_client.Sandbox
            reset = run(method.connect("instance-a", team_id="t"))
            with pytest.raises(DataConnectionUnavailable):
                _ = reset.envd_api_url
            with pytest.raises(DataConnectionUnavailable):
                _ = reset.envd_direct_url
            assert reset.with_options(sandbox_url=second).envd_api_url == second
        assert len(a) == len(b) == 4
        assert all(path == "/health" and headers["X-Access-Token"] == "token-" + headers["E2B-Sandbox-ID"]
                   and headers.get("X-API-Key") is None for _, path, headers in a + b)
        assert all(headers["X-API-Key"] == "team-key" and headers.get("X-Access-Token") is None for _, _, headers in calls)


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize("operation", ["get_info", "list"])
def test_default_template_retries_respect_injected_read_timeout(asynchronous, operation):
    import httpx

    def reply(method, path, headers, count):
        if count == 1:
            return 429, {"Retry-After": "1"}, {"code": "Busy", "message": "wait"}
        return error_response()

    with listener(reply) as (origin, calls):
        http = ApiClient(ConnectionConfig(api_url=origin), timeout=httpx.Timeout(10, read=.25))
        base = AgentSandbox(api_url=origin, credential=credential("user"), api_client=http)
        family = base.AsyncTemplate if asynchronous else base.Template
        try:
            with pytest.raises(CloudApiError) as failure:
                if operation == "list":
                    run(family.list(team_id="team").next_items())
                else:
                    run(family.get_info("tpl", team_id="team"))
            assert (failure.value.status_code, failure.value.request_id) == (429, "request-1")
            assert len(calls) == 1
        finally:
            run(http.aclose()) if asynchronous else http.close()
