"""Signed local HTTP requests for the integer and string formats used by the POP contract."""

import asyncio
import inspect
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import pytest
from alibabacloud_credentials.client import Client as CredentialClient
from alibabacloud_credentials.models import Config

from agent_sandbox_sdk import AgentSandbox, CloudApiError


@pytest.fixture
def captured_requests():
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def capture(self):
            body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            requests.append((self.path, json.loads(body) if body else None))
            self.send_response(403)
            self.end_headers()
            self.wfile.write(b'{"code":"Recorded"}')

        do_GET = do_POST = do_PUT = do_PATCH = capture

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        try:
            client = AgentSandbox(
                endpoint=f"http://127.0.0.1:{server.server_port}",
                credential=CredentialClient(Config(type="access_key", access_key_id="local",
                                                   access_key_secret="fixture")),
            )
            yield client, requests
        finally:
            server.shutdown()
            thread.join()


def call(client, prefix, resource, method, **arguments):
    result = getattr(getattr(client, prefix + resource), method)(**arguments)
    if method == "list":
        result = result.next_items()
    if inspect.isawaitable(result):
        return asyncio.run(result)
    return result


@pytest.mark.parametrize("prefix", ["", "Async"])
def test_pop_numeric_boundaries(captured_requests, prefix):
    client, requests = captured_requests
    for bad_page_size in (1.0, True, 2**31, -(2**31) - 1):
        with pytest.raises(ValueError, match="maxResults"):
            call(client, prefix, "Quota", "list", max_results=bad_page_size)
    for bad_rate in (1.0, False, 2**63, -(2**63) - 1):
        with pytest.raises(ValueError, match="scalingCpuPerMinute"):
            call(client, prefix, "Quota", "update", team_id="t", scaling_cpu_per_minute=bad_rate)
    for cpu in (10**40, 10**360, float("inf"), float("nan"), 1.5):
        with pytest.raises(ValueError, match="cpu"):
            call(client, prefix, "Quota", "update", team_id="t", cpu=cpu)
    assert requests == []

    with pytest.raises(CloudApiError) as page:
        call(client, prefix, "Quota", "list", max_results=20)
    assert page.value.code == "Recorded"
    assert requests[-1] == ("/pop/2026-12-15/quotas?maxResults=20", None)

    for rate in (-1, 0, 2**63 - 1, None):
        with pytest.raises(CloudApiError) as quota:
            call(client, prefix, "Quota", "update", team_id="t", scaling_cpu_per_minute=rate)
        assert quota.value.code == "Recorded"
        assert requests[-1] == ("/pop/2026-12-15/teams/t/quota", {"scalingCpuPerMinute": rate})

    largest = (2**24 - 1) * 2**104
    for cpu in (2**24 + 1, largest):
        with pytest.raises(CloudApiError) as quota:
            call(client, prefix, "Quota", "update", team_id="t", cpu=cpu)
        assert quota.value.code == "Recorded"
        assert requests[-1][1] == {"cpu": cpu}

    for method, resource_args in (("create", {"name": "new", "build_config": {"image": "image"}}),
                                  ("update", {"template_id": "template"})):
        before = len(requests)
        with pytest.raises(ValueError):
            call(client, prefix, "Template", method, team_id="t", **resource_args,
                 runtime_config={"cpu": largest + 1})
        assert len(requests) == before
        with pytest.raises(CloudApiError) as template:
            call(client, prefix, "Template", method, team_id="t", **resource_args,
                 runtime_config={"cpu": largest})
        assert template.value.code == "Recorded"
        assert requests[-1][1]["runtimeConfig"] == {"cpu": largest}


@pytest.mark.parametrize("prefix", ["", "Async"])
def test_only_declared_uuid_and_uri_inputs_are_checked(captured_requests, prefix):
    client, requests = captured_requests

    def create_with_callback(uri):
        identity = {"name": "role", "oauth": {"callback_url": uri, "authorization_state": "return"}}
        return call(client, prefix, "Sandbox", "create", team_id="t", template_id="template",
                    iam={"managed_identity": identity})

    for uri in ("/relative/callback", "http://example.test/invalid percent%", "https://a.test/%GG",
                "my-app:/login\n"):
        with pytest.raises(ValueError, match="callbackUrl"):
            create_with_callback(uri)
    snapshot = "49E39933-5776-49B3-B0CA-23128AD90ACD"
    for invalid in ("not-a-uuid", snapshot + "-"):
        with pytest.raises(ValueError, match="snapshotId"):
            call(client, prefix, "Sandbox", "create", team_id="t", snapshot_id=invalid)
    assert requests == []

    for uri in ("urn:example:callback", "my-app:/login", "https://example.test/cb?a=one%20two"):
        with pytest.raises(CloudApiError) as create:
            create_with_callback(uri)
        assert create.value.code == "Recorded"
        assert requests[-1][1]["iam"]["managedIdentity"]["oauth"]["callbackUrl"] == uri

    with pytest.raises(CloudApiError):
        call(client, prefix, "Sandbox", "create", team_id="t", snapshot_id=snapshot,
             client_token="caller-selected-id")
    assert requests[-1][1] == {"snapshotId": snapshot, "clientToken": "caller-selected-id"}
    with pytest.raises(CloudApiError):
        call(client, prefix, "Snapshot", "get_info", team_id="t", snapshot_id="old-id")
    assert requests[-1] == ("/pop/2026-12-15/teams/t/snapshots/old-id", None)
