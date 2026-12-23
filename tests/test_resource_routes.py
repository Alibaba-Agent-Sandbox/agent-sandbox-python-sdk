"""Exercise every public resource operation through the installed build and a signed HTTP listener.

control_routes.tsv and control_results.json contain synthetic 2026-12-15
requests and responses frozen independently of the SDK's dispatch table.
Exercise both normal calls and real signed HTTP rejection handling.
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

from agent_sandbox_sdk import AgentSandbox, CloudApiError, CloudResponseContractError, models


with (Path(__file__).parent / "fixtures" / "control_routes.tsv").open(encoding="utf-8") as stream:
    CASES = list(csv.DictReader(stream, delimiter="\t"))

RESULTS = json.loads((Path(__file__).parent / "fixtures" / "control_results.json").read_text(encoding="utf-8"))
CASES_BY_ACTION = {case["action"]: case for case in CASES}
INSTANCE_OPERATIONS = {"GetSandbox", "DeleteSandbox", "UpdateSandbox", "PauseSandbox",
                       "ConnectSandbox", "AllocateSandboxL4Endpoint"}


@pytest.fixture(scope="module")
def gateway():
    captures = []

    class Handler(BaseHTTPRequestHandler):
        def dispatch(self):
            body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            captures.append((self.command, self.path, self.headers, body))
            action = self.headers.get("x-acs-action")
            case = CASES_BY_ACTION[action]
            status = int(self.headers.get("X-Test-Success-Status", case["status"]))
            payload = RESULTS[case["response"]]["payload"]
            if self.headers.get("X-Test-Scenario") == "denied":
                status = 403
                payload = {"Code": "Forbidden", "Message": "insufficient privilege", "RequestId": "denied-request"}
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
            yield client, captures
        finally:
            server.shutdown()
            thread.join()


def verify_signed_route(case, capture):
    verb, path, headers, body = capture
    url = urlsplit(path)
    version = case.get("api_version") or "2026-12-15"
    assert (verb, url.path) == (case["verb"], f"/pop/{version}/" + case["path"])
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
    assert headers["x-acs-action"] == case["action"] and headers["x-acs-version"] == version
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
            if isinstance(actual, Mapping):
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
    scope = {"X-Test-Scenario": "denied"} if denied else {"X-Test-Success-Status": str(case["status"])}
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
    if result_type == "OperationSuccessResult":
        assert isinstance(result, dict)
        assert json.loads(json.dumps(result)) == example["fields"]
        assert result.request_id == result["request_id"] == "body-request"
    assert result.api_metadata.status_code == int(case["status"])
    assert result.api_metadata.headers["x-acs-request-id"] == "header-request"


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["action"])
@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_public_operation_reaches_its_signed_route(case, use_async, gateway, monkeypatch):
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    client, captures = gateway
    resource = case["resource_method"].split(".")[0]
    bound = getattr(client, ("Async" if use_async else "") + resource)
    arguments = json.loads(case["arguments"])
    before = len(captures)
    asyncio.run(run_operation(bound, case, arguments, use_async, captures))
    assert len(captures) == before + 1
    verify_signed_route(case, captures[-1])
    with pytest.raises(CloudApiError) as err:
        asyncio.run(run_operation(bound, case, arguments, use_async, captures, denied=True))
    assert (err.value.status_code, err.value.code, err.value.request_id) == (403, "Forbidden", "denied-request")
    assert len(captures) == before + 2
    verify_signed_route(case, captures[-1])


@pytest.mark.parametrize("action", [
    "CreateApiKey", "CreateTeam", "CreateSandbox", "ConnectSandbox", "CreateTemplate",
    "CreateSnapshot", "CreateVolume",
])
@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_created_response_returns_same_resource_and_original_status(action, use_async, gateway, monkeypatch):
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    client, captures = gateway
    case = dict(CASES_BY_ACTION[action], status=201)
    resource = case["resource_method"].split(".")[0]
    bound = getattr(client, ("Async" if use_async else "") + resource)
    before = len(captures)
    asyncio.run(run_operation(bound, case, json.loads(case["arguments"]), use_async, captures))
    assert len(captures) == before + 1
    verify_signed_route(case, captures[-1])


def bound_handle(cls):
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
    client, captures = gateway
    cls = client.AsyncSandbox if use_async else client.Sandbox
    case = CASES_BY_ACTION[action]
    args = json.loads(case["arguments"])
    del args["sandbox_id"], args["team_id"]
    handle = bound_handle(cls)
    before = len(captures)
    asyncio.run(run_operation(handle, case, args, use_async, captures))
    assert len(captures) == before + 1
    verify_signed_route(case, captures[-1])


def test_contract_cases_cover_the_public_cloud_methods_and_instance_bindings(gateway):
    client, _ = gateway
    expected = {case["resource_method"] for case in CASES}
    assert len(expected) == len(CASES) == len(CASES_BY_ACTION)
    expected_bound = {CASES_BY_ACTION[action]["resource_method"].split(".")[1] for action in INSTANCE_OPERATIONS}
    helpers = {"Sandbox": {"is_running", "get_host", "download_url", "upload_url",
                         "get_mcp_url", "get_mcp_token", "get_metrics", "with_options"}, "Template": {
        "from_image", "from_debian_image", "from_ubuntu_image", "from_fedora_image",
        "from_alpine_image", "from_arch_image", "from_python_image", "from_node_image",
        "from_bun_image", "from_base_image",
    }}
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
        assert actual == expected


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_signed_requests_preserve_service_defined_combinations(gateway, use_async):
    client, captures = gateway
    prefix = "Async" if use_async else ""
    sandbox = getattr(client, prefix + "Sandbox")
    quota = getattr(client, prefix + "Quota")

    def call(method, **arguments):
        result = method(**arguments)
        return asyncio.run(result) if use_async else result

    create = {"team_id": "t", "template_id": "tpl"}
    update = {"team_id": "t", "sandbox_id": "s"}

    def identity(oauth):
        return {"managed_identity": {"name": "reports", "oauth": oauth}}

    for method, args, expected in [
        (sandbox.create, {**create, "timeout": 2, "idle_timeout": 60}, {"timeout": 2, "idleTimeout": 60}),
        (sandbox.update, {**update, "timeout": 300, "idle_timeout": 301}, {"timeout": 300, "idleTimeout": 301}),
        (sandbox.create, {**create, "iam": identity({"user_id": "u", "user_assertion_ref": "ref"})},
         {"iam": {"managedIdentity": {"name": "reports", "oauth": {"userId": "u", "userAssertionRef": "ref"}}}}),
        (sandbox.create, {**create, "iam": identity({"authorization_state": "opaque"})},
         {"iam": {"managedIdentity": {"name": "reports", "oauth": {"authorizationState": "opaque"}}}}),
        (sandbox.create, {**create, "iam": identity({"callback_url": "app:/callback"})},
         {"iam": {"managedIdentity": {"name": "reports", "oauth": {"callbackUrl": "app:/callback"}}}}),
        (sandbox.create, {**create, "metadata": {"fc.sandbox.id": "old-id", "layerTemplateMounts": "[]"}},
         {"metadata": {"fc.sandbox.id": "old-id", "layerTemplateMounts": "[]"}}),
        (sandbox.update, {**update, "volume_mounts": [{"name": "a", "path": "/data/a/"},
                                                      {"name": "b", "path": "/data/a"}]},
         {"volumeMounts": [{"name": "a", "path": "/data/a/"}, {"name": "b", "path": "/data/a"}]}),
        (sandbox.create, {**create, "volume_mounts": [{"name": "a", "path": "/"}]},
         {"volumeMounts": [{"name": "a", "path": "/"}]}),
        (sandbox.allocate_l4_endpoint, {**update, "internal_port": 8100, "protocol": "udp"},
         {"protocol": "udp", "internalPort": 8100}),
        (quota.update, {"team_id": "t", "scaling_cpu_per_minute": -2}, {"scalingCpuPerMinute": -2}),
    ]:
        before = len(captures)
        call(method, **args)
        assert len(captures) == before + 1
        if "template_id" in args:
            expected["templateId"] = "tpl"
        assert json.loads(captures[-1][3]) == expected

    mounts = [{"name": "work", "path": "/work/a"}, {"name": "work", "path": "/work/b"}]
    oauth = {"user_id": "u", "authorization_state": "opaque", "callback_url": "app:/callback"}
    call(sandbox.create, **create, timeout=2, idle_timeout=59, iam=identity(oauth), volume_mounts=mounts)
    request = json.loads(captures[-1][3])
    assert (request["timeout"], request["idleTimeout"], request["volumeMounts"]) == (2, 59, mounts)
    assert request["iam"]["managedIdentity"]["oauth"] == {
        "userId": "u", "authorizationState": "opaque", "callbackUrl": "app:/callback",
    }
    call(sandbox.create, **create, timeout=0, idle_timeout=600)
    assert json.loads(captures[-1][3])["timeout"] == 0
    call(sandbox.update, **update, idle_timeout=None)
    assert json.loads(captures[-1][3]) == {"idleTimeout": None}
    call(sandbox.update, **update, idle_timeout=300)
    assert json.loads(captures[-1][3]) == {"idleTimeout": 300}
    call(sandbox.allocate_l4_endpoint, **update, internal_port=8100, protocol="TcP")
    assert json.loads(captures[-1][3]) == {"internalPort": 8100, "protocol": "TcP"}
    call(quota.update, team_id="t", scaling_cpu_per_minute=-1)
    assert json.loads(captures[-1][3]) == {"scalingCpuPerMinute": -1}


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize("wire_id", [None, "", " \t", "actual-body-id"])
def test_snapshot_list_and_detail_read_the_same_valid_id_as_response_metadata(gateway, monkeypatch, use_async, wire_id):
    client, captures = gateway
    start = len(captures)
    for action in ("ListSnapshots", "GetSnapshot"):
        case = CASES_BY_ACTION[action]
        example = RESULTS[case["response"]]
        payload = {**example["payload"], "requestId": wire_id, "success": True, "httpStatusCode": 201}
        if action == "ListSnapshots":
            payload["totalCount"] = 11
        monkeypatch.setitem(example, "payload", payload)

    async def invoke():
        service = client.AsyncSnapshot if use_async else client.Snapshot
        pages = service.list(team_id="t")
        items = await pages.next_items() if use_async else pages.next_items()
        info = service.get_info("snap", team_id="t")
        info = await info if use_async else info
        assert items[0].snapshot_id == info.snapshot.snapshot_id == "snap"
        assert pages.last_result.total_count == 11
        for result in (pages.last_result, info):
            assert result.request_id == result.api_metadata.request_id == (wire_id if wire_id and wire_id.strip() else "header-request")
            assert result.api_metadata.envelope_fields["success"] is True
            assert result.api_metadata.envelope_fields["httpStatusCode"] == 201
            assert result.api_metadata.status_code == 200

    asyncio.run(invoke())
    assert [headers["x-acs-action"] for _, _, headers, _ in captures[start:]] == ["ListSnapshots", "GetSnapshot"]


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize("usage", ["missing", None, {"cpu": 0, "instanceCount": 0}], ids=["missing", "null", "zeros"])
def test_quota_update_requires_usage_in_the_success_response(gateway, monkeypatch, use_async, usage):
    client, captures = gateway
    receipt = RESULTS[CASES_BY_ACTION["UpdateTeamQuota"]["response"]]
    payload = {**receipt["payload"]}
    if usage == "missing":
        del payload["usage"]
    else:
        payload["usage"] = usage
    monkeypatch.setitem(receipt, "payload", payload)
    start = len(captures)

    async def update():
        resource = client.AsyncQuota if use_async else client.Quota
        result = resource.update(team_id="t", instance_count=0)
        return await result if use_async else result

    if isinstance(usage, dict):
        result = asyncio.run(update())
        assert (result.usage.cpu, result.usage.instance_count) == (0, 0)
        assert result.api_metadata.request_id == "body-request"
    else:
        with pytest.raises(CloudResponseContractError) as error:
            asyncio.run(update())
        assert (error.value.field_path, error.value.status_code, error.value.request_id) == ("$.usage", 200, "body-request")
    assert [headers["x-acs-action"] for _, _, headers, _ in captures[start:]] == ["UpdateTeamQuota"]
