"""Exercise every public resource operation through the installed build and a local HTTP listener.

control_routes.tsv freezes the SDK's Sandbox/2026-08-20 and SbxGW operations.
Its routes and inputs are independent of the SDK's dispatch table.
control_results.json pairs service response examples
with their expected public model fields. All examples use synthetic identifiers.
"""

import asyncio
import csv
import hashlib
import hmac
import inspect
import json
from collections.abc import Mapping
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import parse_qs, urlsplit

import pytest
from alibabacloud_credentials.client import Client as CredentialClient
from alibabacloud_credentials.models import Config

from agent_sandbox_sdk import AgentSandbox, CloudApiError, models


with (Path(__file__).parent / "fixtures" / "control_routes.tsv").open(encoding="utf-8") as stream:
    CASES = list(csv.DictReader(stream, delimiter="\t"))

RESULTS = json.loads((Path(__file__).parent / "fixtures" / "control_results.json").read_text(encoding="utf-8"))
CASES_BY_ACTION = {case["action"]: case for case in CASES}
GATEWAY_ROUTES = {(case["verb"], case["path"]): case for case in CASES if case["service"] == "gateway"}
INSTANCE_OPERATIONS = {"GetSandbox", "DeleteSandbox", "UpdateSandbox", "PauseSandbox",
                       "ConnectSandbox", "AllocateSandboxL4Endpoint", "AppendSandboxMounts"}


@pytest.fixture(scope="module")
def gateway():
    captures = []

    class Handler(BaseHTTPRequestHandler):
        def dispatch(self):
            body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            captures.append((self.command, self.path, self.headers, body))
            action = self.headers.get("x-acs-action")
            if action:
                case = CASES_BY_ACTION[action]
            else:
                case = GATEWAY_ROUTES[self.command, urlsplit(self.path).path]
            status, payload = int(case["status"]), RESULTS[case["response"]]["payload"]
            if self.headers.get("X-Test-Scenario") == "denied":
                status = 403
                payload = {"Code": "Forbidden", "Message": "insufficient privilege", "RequestId": "denied-request"}
                if case["service"] == "gateway":
                    payload = {"code": "Forbidden", "message": "insufficient privilege", "requestId": "denied-request"}
            data = b"" if payload is None else json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("x-acs-request-id", "header-request")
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
            yield client, captures, f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join()


def team_client(origin):
    return AgentSandbox(endpoint=origin, sandbox_endpoint=origin,
                        api_key_team_id="t", api_key="local-team-key")


def verify_route(case, capture):
    verb, path, headers, body = capture
    url = urlsplit(path)
    expected_path = case["path"] if case["service"] == "gateway" else "/pop/2026-08-20/" + case["path"]
    assert (verb, url.path) == (case["verb"], expected_path)
    expected_query = json.loads(case["query"])
    expected_query = {name: values if isinstance(values, list) else [values]
                      for name, values in expected_query.items()}
    if expected_query:
        assert parse_qs(url.query, keep_blank_values=True, strict_parsing=True) == expected_query
    else:
        assert url.query == ""
    if case["body"] == "-":
        assert body == b"" and headers.get("content-type") is None
    else:
        assert headers.get_content_type() == "application/json"
        assert json.loads(body) == json.loads(case["body"])
    if case["service"] == "gateway":
        assert headers["x-api-key"] == "local-team-key"
        assert all(headers.get(name) is None for name in (
            "Authorization", "x-acs-action", "x-access-token", "e2b-traffic-access-token"
        ))
        return
    assert headers.get("x-api-key") is None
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


def check_fields(value, expected):
    """Resolve explicit public attributes, lists and maps from a frozen example."""
    for path, wanted in expected.items():
        actual = value
        for name in path.split("."):
            if name in ("api_metadata", "extra_fields") and isinstance(actual, models.CloudInfo):
                actual = getattr(actual, name)
            elif isinstance(actual, Mapping):
                actual = actual[name]
            elif isinstance(actual, list):
                actual = actual[int(name)]
            else:
                actual = getattr(actual, name)
        assert actual == wanted, path
        if isinstance(wanted, bool):
            assert type(actual) is bool, path


async def run_operation(bound, case, arguments, use_async, captures, *, denied=False):
    resource, method = case["resource_method"].split(".")
    example = RESULTS[case["response"]]
    before = len(captures)
    scope = {"X-Test-Scenario": "denied"} if denied else {}
    value = getattr(bound, method)(**arguments, api_headers=scope)
    result_type = case["result_type"]
    if method == "list":
        assert not inspect.isawaitable(value) and len(captures) == before
        pager = value
        items = await pager.next_items() if use_async else pager.next_items()
        assert not pager.has_next
        item_type, result_type = result_type.removeprefix("CloudPaginator[").removesuffix("]").split(", ")
        assert len(items) == 1 and isinstance(items[0], getattr(models, item_type))
        result = pager.last_result
        assert items[0] is getattr(result, example["items"])[0]
    else:
        result = await value if use_async else value
    if result_type == "bool":
        assert result is True  # Both the 200 and the regional alias route's 403 mean occupied.
        return
    assert not denied, "Expected the denied request to raise a cloud error"
    if result_type == "Self":
        assert isinstance(result, bound if isinstance(bound, type) else type(bound))
        assert (result.sandbox_id, result.team_id) == ("s", "t")
        if not isinstance(bound, type):
            assert result is bound
        result = result.result
        result_type = "SandboxConnectionResult"
    assert isinstance(result, getattr(models, result_type)), (resource, method)
    check_fields(result, example["fields"])
    assert result.api_metadata.status_code == int(case["status"])
    assert result.api_metadata.headers["x-acs-request-id"] == "header-request"


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["action"])
@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_public_operation_reaches_its_http_route(case, use_async, gateway, monkeypatch):
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    client, captures, origin = gateway
    resource = case["resource_method"].split(".")[0]
    if case["service"] == "gateway":
        client = team_client(origin)
    bound = getattr(client, ("Async" if use_async else "") + resource)
    arguments = json.loads(case["arguments"])
    before = len(captures)
    asyncio.run(run_operation(bound, case, arguments, use_async, captures))
    preflight_action = {"DeleteTemplate": "GetTemplate", "UpdateTemplate": "GetTemplate"}.get(case["action"])
    preflight = preflight_action is not None
    assert len(captures) == before + 1 + preflight
    if preflight:
        verify_route(CASES_BY_ACTION[preflight_action], captures[before])
    verify_route(case, captures[-1])
    if case["result_type"] == "bool":
        asyncio.run(run_operation(bound, case, arguments, use_async, captures, denied=True))
    else:
        with pytest.raises(CloudApiError) as err:
            asyncio.run(run_operation(bound, case, arguments, use_async, captures, denied=True))
        assert (err.value.status_code, err.value.code, err.value.request_id) == (403, "Forbidden", "denied-request")
    assert len(captures) == before + 2 + preflight
    verify_route(CASES_BY_ACTION[preflight_action] if preflight else case, captures[-1])


def bound_handle(cls):
    # Local binding is available in both builds, independent of cloud create support.
    # The identity comes from the successful target connection model.
    metadata = models.ApiMetadata(status_code=200, headers={})
    connection = models.SandboxConnectionResult(sandbox=models.SandboxConnectionInfo(
        api_metadata=metadata,
        sandbox_id="s", team_id="t", state="running", on_timeout="kill", auto_resume=False,
        domain="example.test", access_token="synthetic",
    ), api_metadata=metadata, code="200", message="success",
        request_id="body-request")
    return cls(connection=connection, envd_version="0.5.2", envd_url="http://127.0.0.1:1")


@pytest.mark.parametrize("action", sorted(INSTANCE_OPERATIONS))
@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_instance_control_uses_bound_identity(action, use_async, gateway, monkeypatch):
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    _, captures, origin = gateway
    client = team_client(origin)
    case = CASES_BY_ACTION[action]
    cls = client.AsyncSandbox if use_async else client.Sandbox
    args = json.loads(case["arguments"])
    del args["sandbox_id"], args["team_id"]
    handle = bound_handle(cls)
    before = len(captures)
    asyncio.run(run_operation(handle, case, args, use_async, captures))
    assert len(captures) == before + 1
    verify_route(case, captures[-1])


def test_contract_cases_cover_the_public_cloud_methods_and_instance_bindings(gateway):
    client, _, _ = gateway
    expected = {case["resource_method"] for case in CASES}
    assert len(expected) == len(CASES) == len(CASES_BY_ACTION)
    expected_bound = {CASES_BY_ACTION[action]["resource_method"].split(".")[1] for action in INSTANCE_OPERATIONS}
    helpers = {"Sandbox": {"is_running", "get_host", "download_url", "upload_url",
                         "get_mcp_url", "get_mcp_token", "get_metrics", "with_options"}, "Template": {
                     "list_available", "from_image", "from_debian_image", "from_ubuntu_image", "from_fedora_image",
                     "from_alpine_image", "from_arch_image", "from_python_image", "from_node_image", "from_bun_image",
                     "from_base_image", "from_template", "from_dockerfile", "from_aws_registry", "from_gcp_registry",
                     "skip_cache", "to_json", "to_dockerfile"}, "Volume": {"list_available"}}
    for prefix in ("", "Async"):
        actual = set()
        for name, cls in vars(client).items():
            if not isinstance(cls, type) or name.startswith("Async") != bool(prefix):
                continue
            resource = name.removeprefix(prefix)
            public = {n for n, fn in inspect.getmembers(cls, callable) if not n.startswith("_")}
            resource_helpers = helpers.get(resource, set())
            if resource == "Sandbox":
                resource_helpers = resource_helpers | {"aclose" if prefix else "close"}
            assert resource_helpers <= public
            methods = public - resource_helpers
            for method in methods:
                options = inspect.signature(getattr(cls, method)).parameters
                assert {"request_timeout", "api_headers"} <= options.keys(), f"{name}.{method}"
            actual.update(f"{resource}.{n}" for n in methods)
            if resource == "Sandbox":
                handle = bound_handle(cls)
                bound = set()
                for method in methods:
                    explicit = inspect.signature(getattr(cls, method)).parameters
                    instance = inspect.signature(getattr(handle, method)).parameters
                    if explicit != instance:
                        implicit = {"sandbox_id", "team_id"}
                        if method == "connect":
                            implicit.add("data_plane")
                        assert explicit.keys() - instance.keys() == implicit
                        assert not instance.keys() - explicit.keys()
                        bound.add(method)
                assert bound == expected_bound
        # A template build owns a reservation followed by a trigger and optional
        # log polling or file upload. test_template_build_routes verifies these
        # public methods using a multi-request HTTP fixture.
        assert actual == expected | {"Template.build", "Template.build_in_background"}


def test_regional_resources_are_bound_on_the_public_client(gateway):
    client, _, _ = gateway
    annotations = inspect.get_annotations(AgentSandbox)
    for resource in ("CustomDomain", "ResourceUsage"):
        for prefix in ("", "Async"):
            assert hasattr(client, prefix + resource)
            assert prefix + resource in annotations
    assert not hasattr(client, "ResourceTag")
