"""Exercise every public resource operation through the installed build and a signed HTTP listener.

control_routes.tsv freezes the 40 retained Sandbox/2026-08-20 actions and 13
operations from the supplied SbxGW draft. Its routes and inputs are independent
of the SDK's dispatch table. Only synthetic identifiers and credentials are used.
"""

import asyncio
import csv
import hashlib
import hmac
import inspect
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit

import pytest
from alibabacloud_credentials.client import Client as CredentialClient
from alibabacloud_credentials.models import Config
from packaging.version import Version

from agent_sandbox_sdk import AgentSandbox, PreviewUnsupportedError, __version__


with (Path(__file__).parent / "fixtures" / "control_routes.tsv").open(encoding="utf-8") as stream:
    CASES = list(csv.DictReader(stream, delimiter="\t"))

PAGE_ITEMS = {
    "listTemplatesV2": "templates", "listSandboxesV2": "sandboxes", "ListApiKeys": "apiKeys",
    "ListCustomDomains": "customDomains", "ListQuota": "quotas", "ListSnapshots": "snapshots",
    "ListTeams": "teams", "ListTemplateCache": "templateCaches", "ListVolumes": "volumes",
    "ListWarmPools": "warmPools",
}


def response_for(action):
    envelope = {"success": True, "code": "Success", "message": "ok", "httpStatusCode": 200, "requestId": "r"}
    sandbox = {"sandboxID": "s", "teamID": "t", "onTimeout": "kill", "autoResume": False, "state": "running"}
    if action in PAGE_ITEMS:
        page = {PAGE_ITEMS[action]: []}
        if action in {"ListTeams", "ListApiKeys"}:
            page.update(pageNumber=1, pageSize=10, total=0)
        if action == "listSandboxesV2":
            page.update(envelope)
        return page
    if action in {"createSandbox", "connectSandbox"}:
        return {**envelope, "sandbox": {**sandbox, "accessToken": "local", "domain": "example.test"}}
    if action in {"getSandboxV2", "updateSandbox"}:
        return {**envelope, "sandbox": sandbox}
    if action in {"createTemplateV2", "getTemplateV2"}:
        return {"templateID": "tpl", "teamID": "t", "name": "example",
                "resourceTags": [], "status": {"state": "ready"}, "plan": "eco"}
    if action in {"deleteSandbox", "deleteTemplateV2"}:
        return None
    if action == "pauseSandbox":
        return envelope
    if action == "allocateSandboxL4Endpoint":
        return {**envelope, "endpoint": {"host": "example.test", "port": 12345, "internalPort": 8080, "protocol": "tcp"}}
    if action in {"CreateCustomDomain", "GetCustomDomain", "UpdateCustomDomain"}:
        return {"domainName": "domain"}
    return {}


@pytest.fixture(scope="module")
def gateway():
    captures = []
    replies = {case["action"]: int(case["status"]) for case in CASES}

    class Handler(BaseHTTPRequestHandler):
        def dispatch(self):
            body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            captures.append((self.command, self.path, self.headers, body))
            action = self.headers.get("x-acs-action")
            payload = response_for(action)
            data = b"" if payload is None else json.dumps(payload).encode()
            self.send_response(replies.get(action, 400))
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(data)

        do_GET = do_POST = do_PUT = do_DELETE = do_PATCH = dispatch

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        try:
            client = AgentSandbox(endpoint=f"http://127.0.0.1:{server.server_port}", credential=CredentialClient(
                Config(type="access_key", access_key_id="local-test", access_key_secret="local-secret")
            ))
            yield client, captures
        finally:
            server.shutdown()
            thread.join()


def verify_signed_route(case, capture):
    verb, path, headers, body = capture
    url = urlsplit(path)
    assert (verb, url.path) == (case["verb"], "/pop/2026-08-20/" + case["path"])
    assert headers["x-acs-action"] == case["action"] and headers["x-acs-version"] == "2026-08-20"
    algorithm, fields = headers["Authorization"].split(" ", 1)
    parts = dict(field.split("=", 1) for field in fields.split(","))
    assert algorithm == "ACS3-HMAC-SHA256" and parts["Credential"] == "local-test"
    names = parts["SignedHeaders"].split(";")
    assert {"host", "x-acs-action", "x-acs-content-sha256"} <= set(names)
    canonical_headers = "".join(f"{name}:{headers[name].strip()}\n" for name in names)
    digest = hashlib.sha256(body).hexdigest()
    assert headers["x-acs-content-sha256"] == digest
    canonical = "\n".join((verb, url.path, url.query, canonical_headers, parts["SignedHeaders"], digest))
    signing_string = algorithm + "\n" + hashlib.sha256(canonical.encode()).hexdigest()
    assert parts["Signature"] == hmac.new(b"local-secret", signing_string.encode(), hashlib.sha256).hexdigest()


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["action"])
@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_public_operation_reaches_its_signed_route(case, use_async, gateway, monkeypatch):
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    client, captures = gateway
    before = len(captures)
    resource, method = case["resource_method"].split(".")
    bound = getattr(client, ("Async" if use_async else "") + resource)

    async def call():
        value = getattr(bound, method)(**json.loads(case["arguments"]))
        if method == "list":
            assert not inspect.isawaitable(value) and len(captures) == before
            paginator = value
            items = await paginator.next_items() if use_async else paginator.next_items()
            assert items == [] and not paginator.has_next
            return paginator.last_metadata
        result = await value if use_async else value
        if case["action"] in {"createSandbox", "connectSandbox"}:
            assert result.sandbox_id == "s" and result.team_id == "t"
            return result.result.api_metadata
        return result.api_metadata

    if Version(__version__) == Version("0.0.1-preview") and case["service"] == "target":
        with pytest.raises(PreviewUnsupportedError) as error:
            asyncio.run(call())
        assert error.value.operation_id == case["action"] and len(captures) == before
        return
    metadata = asyncio.run(call())
    assert len(captures) == before + 1 and metadata.status_code == int(case["status"])
    verify_signed_route(case, captures[-1])
