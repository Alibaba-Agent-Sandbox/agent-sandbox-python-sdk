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

import pytest
from alibabacloud_credentials.client import Client as CredentialClient
from alibabacloud_credentials.models import Config

from agent_sandbox_sdk import AgentSandbox, ApiClient, CloudApiError, ConnectionConfig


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
            self.send_header("X-View", "first")
            self.send_header("X-View", "second")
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
        token = parse_qs(urlsplit(path).query).get("nextToken")
        body = {"teams": [{"teamId": "2" if token else "1", "name": headers["X-View"]}]}
        if not token:
            body["nextToken"] = "cursor-2"
        return 200, {}, body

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
        assert pagers[0].last_metadata.header_values["x-view"] == ["first", "second"]
        family = base.AsyncTeam if asynchronous else base.Team
        assert run(family.list(max_results=1).next_items())[0].name == "root"
        assert [parse_qs(urlsplit(path).query).get("nextToken") for _, path, _ in calls] == [
            None, None, ["cursor-2"], ["cursor-2"], None]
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
                assert fail.value.header_values["x-view"] == ["first", "second"]
                assert fail.value.request_id == f"request-{len(calls)}"
        messages = [record.getMessage() for record in caplog.records if record.name == "agent_sandbox_sdk.http"]
        assert len(messages) == 4
        assert all("private-value" not in m and "ident" not in m and "127.0.0.1" in m for m in messages)


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_origin_changes_bind_new_auth_and_isolate_previous_session(asynchronous):
    with listener(error_response) as (first, original), listener(error_response) as (second, foreign):
        transport = ApiClient(ConnectionConfig(api_url=first)).with_cookies({"session": "initial"})
        one, two = credential("first-id"), credential("second-id")
        base = AgentSandbox(api_url=first, credential=one, api_headers={"X-Origin": "initial"}, api_client=transport)
        try:
            with pytest.raises(ValueError, match="credential"):
                base.with_options(api_url=second)
            other = base.with_options(api_url=second, credential=two)
            for view in (base, other):
                with pytest.raises(CloudApiError):
                    family = view.AsyncTeam if asynchronous else view.Team
                    run(family.get_info("id"))
        finally:
            run(transport.aclose()) if asynchronous else transport.close()
        assert len(original) == 1 and len(foreign) == 1
        assert original[0][2]["Cookie"] == "session=initial"
        assert "first-id" in original[0][2]["Authorization"]
        assert all(h["Cookie"] is None and h["X-Origin"] is None for _, _, h in foreign)
        assert "second-id" in foreign[0][2]["Authorization"] and foreign[0][2]["X-API-Key"] is None


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_cloud_and_bound_envd_and_metrics_bypass_proxy(asynchronous, monkeypatch, caplog):
    def respond(method, path, headers, count):
        sandbox = {"sandboxId": "instance", "teamId": "t", "domain": "example.test",
                   "state": "running", "onTimeout": "kill", "autoResume": False}
        if path.endswith("/connect"):
            sandbox.update(envdVersion="0.6.1", accessToken="instance-secret")
        if path == "/health":
            return 204, {}, None
        if path.endswith("/metrics"):
            return 200, {}, []
        if path.endswith("/List"):
            return 200, {"Content-Type": "application/json"}, {"processes": []}
        return 200, {}, {"code": "OK", "message": "", "sandbox": sandbox}

    with listener(respond) as (origin, calls), listener(error_response) as (proxy, proxy_calls):
        for key in ("HTTP_PROXY", "http_proxy", "ALL_PROXY", "all_proxy"):
            monkeypatch.setenv(key, proxy)
        for key in ("NO_PROXY", "no_proxy"):
            monkeypatch.setenv(key, "")
        sdk = AgentSandbox(api_url=origin, credential=credential("primary"), sandbox_url=origin)
        view = sdk.with_options(proxy="", debug=True)
        family = view.AsyncSandbox if asynchronous else view.Sandbox
        handle = run(family.connect("instance", team_id="t", api_headers={"X-Instance": "original"}))
        with caplog.at_level(logging.WARNING):
            scoped = handle.with_options(api_headers={"X-Once": "yes"})
            assert run(scoped.get_info()).state == "running"
            assert run(scoped.is_running())
            assert run(scoped.commands.list()) == []
            assert run(scoped.get_metrics(api_url=origin, api_key="team-secret", proxy="")) == []
            assert run(handle.get_info()).state == "running"
            assert run(scoped.get_metrics(debug=True)) == []
        assert not proxy_calls and len(calls) == 6
        assert calls[1][2]["X-Once"] == "yes" and calls[1][2]["X-Instance"] == "original"
        assert calls[-1][2]["X-Once"] is None
        assert calls[2][2]["X-Access-Token"] == "instance-secret" and calls[2][2]["X-API-Key"] is None
        assert calls[3][2]["X-Access-Token"] == "instance-secret" and calls[4][2]["X-API-Key"] == "team-secret"
        logs = [r.getMessage() for r in caplog.records if r.name == "agent_sandbox_sdk.http"]
        assert len(logs) == 5 and all("secret" not in line and "/health" not in line for line in logs)
        with pytest.raises(ValueError, match="sandbox ID"):
            handle.with_options(api_url=proxy, credential=credential("secondary"))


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
