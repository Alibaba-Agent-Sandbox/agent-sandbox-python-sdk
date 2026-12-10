"""Public get/list preserve each successful service state and its 404 boundary."""
import asyncio
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import inspect
import json
from threading import Thread
from urllib.parse import parse_qs, urlsplit

import pytest
from alibabacloud_credentials.client import Client as CredentialClient
from alibabacloud_credentials.models import Config

from agent_sandbox_sdk import AgentSandbox, CloudApiError


CURRENT_DETAILS = ("running", "paused", "snapshotting", "snapshot_failed")
LIST_STATES = CURRENT_DETAILS + ("terminated",)
FUTURE = "future_success_state"


@pytest.fixture(scope="module")
def state_service():
    observed = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            state = self.headers["X-Test-State"]
            route = urlsplit(self.path)
            endpoint = route.path
            is_list = endpoint.endswith("/sandboxes")
            expected = "/v2/sandboxes" if is_list else "/sandboxes/s"
            observed.append((endpoint, parse_qs(route.query), state))
            status = 200
            if endpoint != expected:
                status, body = 400, {}
            elif not is_list and state == "service-expired":
                status = 404
                body = {"code": 404, "message": "sandbox not found"}
            else:
                item = {"sandboxID": "s", "state": state, "metadata": {"project": "local"}}
                body = [item] if is_list else item
            content = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        try:
            origin = f"http://127.0.0.1:{server.server_port}"
            extra = {"api_key": "local-key", "api_key_team_id": "t", "sandbox_endpoint": origin}
            credentials = CredentialClient(Config(type="access_key", access_key_id="local-id",
                                                  access_key_secret="local-secret"))
            yield AgentSandbox(endpoint=origin, credential=credentials, **extra), observed
        finally:
            server.shutdown()
            thread.join()


async def resolved(value):
    return await value if inspect.isawaitable(value) else value


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_detail_and_list_state_preservation(state_service, monkeypatch, asynchronous):
    for variable in ("NO_PROXY", "no_proxy"):
        monkeypatch.setenv(variable, "127.0.0.1")
    cloud, calls = state_service
    sandbox = cloud.AsyncSandbox if asynchronous else cloud.Sandbox
    recognized = LIST_STATES
    start = len(calls)
    wanted = []
    base = "/sandboxes"
    list_path = "/v2/sandboxes"

    async def exercise():
        for state in (*recognized, FUTURE):
            scope = {"X-Test-State": state}
            # A successful forward-compatible state is returned unchanged. The
            # server owns the mapping from FC, including the detail/list split.
            if state != "terminated":
                info = await resolved(sandbox.get_info("s", team_id="t", api_headers=scope))
                assert (info.sandbox_id, info.state, info.api_metadata.status_code) == ("s", state, 200)
                wanted.append((base + "/s", {}, state))
            filters = {"state": [state]} if state in recognized else {}
            pages = sandbox.list(team_id="t", api_headers=scope, **filters)
            assert pages.has_next
            values = await resolved(pages.next_items())
            assert [(item.sandbox_id, item.state) for item in values] == [("s", state)]
            assert not pages.has_next and pages.last_metadata.status_code == 200
            requested = state if filters else ",".join(LIST_STATES)
            wanted.append((list_path, {"limit": ["20"], **({"state": [state]} if filters else {})}, state))
        with pytest.raises(CloudApiError) as seen:
            await resolved(sandbox.get_info("s", team_id="t", api_headers={"X-Test-State": "service-expired"}))
        assert seen.value.status_code == 404
        assert seen.value.code == 404
        wanted.append((base + "/s", {}, "service-expired"))

    asyncio.run(exercise())
    assert calls[start:] == wanted
