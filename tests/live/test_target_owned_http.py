"""Drive target write scenarios through public SDKs with signed loopback HTTP and a private TCP listener."""
import asyncio
import io
import json
import shlex
import socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from runpy import run_path
from threading import Thread
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

import pytest
from alibabacloud_credentials.client import Client as CredentialClient
from alibabacloud_credentials.models import Config

from agent_sandbox_sdk import AgentSandbox, CloudApiError
from agent_sandbox_sdk import AsyncSandboxHandle, SandboxHandle, DataPlanePlugin

CONNECTION = {"domain": "example.test", "accessToken": "fixture-envd", "trafficAccessToken": "fixture-traffic"}

class Service:
    def __init__(self):
        self.events = []
        self.rows = {}
        self.invalid_version = False
        self.omit_request_id = False
        self.wrong_create_id = False
        self.uncertain_create = None
        self.foreign_on_cleanup = None
        self.quota_failure = None

    def respond(self, action, path, body):
        self.events.append((action, path, body))
        group = next(name for name in ("Quota", "ApiKey", "Volume", "Snapshot", "Sandbox", "Team", "Template") if name in action)
        field = group[:1].lower() + group[1:]
        row = self.rows.get(group)
        if self.invalid_version:
            return 400, {"code": "InvalidVersion", "message": "version unavailable"}
        if self.omit_request_id and action.startswith("List"):
            fields = {"ListQuota": "quotas", "ListTeams": "teams", "ListSandboxes": "sandboxes",
                      "ListVolumes": "volumes", "ListApiKeys": "apiKeys", "ListTemplates": "templates",
                      "ListSnapshots": "snapshots"}
            return 200, {fields[action]: [], "maxResults": 100}
        if action.startswith("List"):
            rows = [row] if row is not None else []
            name = parse_qs(urlsplit(path).query).get("name", [None])[0]
            collection = "sandboxes" if group == "Sandbox" else field + "s"
            return 200, {collection: [item for item in rows if not name or name == item["name"]], "maxResults": 100}
        if action == "UpdateTeamQuota":
            if self.quota_failure:
                status, code, keep = self.quota_failure
                if keep:
                    self.rows[group] = {"tagValue": "owned", **body}
                return status, {"code": code, "message": "quota write not confirmed"}
            self.rows[group] = {"tagValue": "owned", **body}
            return 200, {"quota": self.rows[group], "usage": {}}
        if action.startswith("Create"):
            if group == "Sandbox":
                row = {"teamId": "t", "sandboxId": "s", "metadata": body["metadata"], "state": "running",
                       "onTimeout": "kill", "autoResume": False, "timeout": body["timeout"]}
            elif group == "ApiKey":
                row = {"teamId": "t", "apiKeyId": "owned", "name": body["name"], "status": "active",
                       "apiKeyValue": "ephemeral-test-value"}
            elif group == "Snapshot":
                row = {"teamId": "t", "snapshotId": "owned", "name": body["name"],
                       "sourceSandboxId": body["sandboxId"], "status": "Creating"}
            elif group == "Team":
                row = {"teamId": "owned", "name": body["name"], "description": body["description"]}
            elif group == "Template":
                row = {"teamId": "t", "templateId": "owned", "name": body["name"], "templateType": body["templateType"], "qos": "economy",
                       "runtimeConfig": body["runtimeConfig"], "resourceTags": body["resourceTags"], "status": {"state": "ready"}}
            else:
                row = {"teamId": "t", "volumeId": "owned", "name": body["name"], "storageClass": "OSS",
                       "ossVolumeConfig": body["ossVolumeConfig"]}
            self.rows[group] = row
            if self.uncertain_create:
                status, code = self.uncertain_create
                return status, {"code": code, "message": "creation outcome requires lookup"}
            if self.wrong_create_id:
                return 200, {field: {**row, field + "Id": "foreign"}}
            return 200, {field: row | CONNECTION if group == "Sandbox" else row}
        if row is None or "/foreign" in path:
            return 404, {"code": group + "NotFound", "message": "not found"}
        if action.startswith(("Get", "Describe")):
            if group == "Snapshot" and sum(a == "GetSnapshot" for a, _, _ in self.events) >= 2:
                row["status"] = "Available"
            if group == "Quota":
                return 200, {"quota": row, "usage": {}}
            return 200, {field: row}
        if action.startswith("Update"):
            row.update(body)
            if self.foreign_on_cleanup:
                row[self.foreign_on_cleanup] = "unrelated"
            return 200, {field: row}
        if action == "ResetApiKey":
            row["apiKeyValue"] = "rotated-test-value"
            return 200, {field: row}
        if action == "PauseSandbox":
            assert body == {"memory": True}
            row["state"] = "paused"
            return 200, {}
        if action == "ConnectSandbox":
            assert row["state"] == "paused"
            row["state"] = "running"
            return 200, {field: row | CONNECTION}
        if action == "AllocateSandboxL4Endpoint":
            return 200, {"endpoint": {"host": "127.0.0.1", "port": self.tcp_port,
                                      "internalPort": body["internalPort"], "protocol": body["protocol"]}}
        if action.startswith("Delete"):
            if group == "ApiKey":
                assert row["status"] == "inactive"
            del self.rows[group]
            return 200, {}
        raise AssertionError(action)


@pytest.fixture
def fixture(monkeypatch):
    service = Service()
    class Handler(BaseHTTPRequestHandler):
        def dispatch(self):
            assert self.headers.get("Authorization") and self.headers["x-acs-version"] == "2026-12-15"
            body = self.rfile.read(int(self.headers.get("content-length", "0")))
            status, payload = service.respond(self.headers["x-acs-action"], self.path, json.loads(body) if body else {})
            envelope = {"code": "200", "message": "ok"}
            if not service.omit_request_id:
                envelope["requestId"] = "request-fixture"
            data = json.dumps({**envelope, **payload}).encode()
            self.send_response(status)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = dispatch
        def log_message(self, *args):
            pass

    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    monkeypatch.setenv("SDK_ACCEPTANCE_OWNED_TEAM_ID", "t")
    monkeypatch.setenv("SDK_ACCEPTANCE_TEMPLATE_IMAGE", "example.test/fixture:v1")
    monkeypatch.setenv("SDK_ACCEPTANCE_OSS_BUCKET", "fixture-bucket")
    monkeypatch.setenv("SDK_ACCEPTANCE_OSS_ENDPOINT", "https://oss-fixture.test")
    monkeypatch.setenv("SDK_ACCEPTANCE_L4_INGRESS_VPC", json.dumps({
        "vpc_id": "vpc-test", "security_group_id": "sg-test", "v_switch_ids": ["vsw-test"]}))
    cred = CredentialClient(Config(type="access_key", access_key_id="fixture", access_key_secret="fixture"))
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        try:
            origin = "http://127.0.0.1:" + str(server.server_port)
            yield service, AgentSandbox(endpoint=origin, credential=cred), origin
        finally:
            server.shutdown()
            thread.join()


def driver(name):
    return run_path(str(Path(__file__).with_name(name + ".py")))


@pytest.mark.parametrize("direction", ["sync", "async"])
@pytest.mark.parametrize("group", ["ApiKey", "Volume"])
def test_named_writes_and_independent_cleanup_over_http(fixture, direction, group):
    service, sdk, _ = fixture
    control = driver("control")
    report = io.StringIO()
    calls = control["Calls"](sdk, direction, report)
    asyncio.run(control["owned_key" if group == "ApiKey" else "owned_volume"](calls))
    assert not calls.failed and not service.rows
    methods = [action for action, _, _ in service.events]
    suffix = "DescribeApiKey" if group == "ApiKey" else "GetVolume"
    list_method = "List" + group + "s"
    assert methods[0] == list_method
    cleanup = ["Delete" + group, suffix, list_method]
    if group == "ApiKey":
        cleanup.append(list_method)
    assert methods[-len(cleanup):] == cleanup
    assert methods.count("Create" + group) == methods.count("Delete" + group) == 1
    assert "Update" + group in methods
    if group == "ApiKey":
        assert methods.count("ResetApiKey") == 1
        assert "ephemeral-test-value" not in report.getvalue() and "rotated-test-value" not in report.getvalue()
    rows = [json.loads(line) for line in report.getvalue().splitlines()]
    assert all(row["request_id_present"] for row in rows)


@pytest.mark.parametrize("foreign_field", ["name", "teamId"])
def test_reconcile_create_with_unverified_receipt_and_refuse_foreign_cleanup(fixture, monkeypatch, foreign_field):
    service, sdk, _ = fixture
    control = driver("control")
    async def no_wait(_):
        pass
    monkeypatch.setattr(control["asyncio"], "sleep", no_wait)
    service.wrong_create_id = True
    with pytest.raises(AssertionError):
        asyncio.run(control["owned_volume"](control["Calls"](sdk, "sync", io.StringIO())))
    assert not service.rows
    assert [urlsplit(path).path.split("/")[-1] for action, path, _ in service.events if action == "DeleteVolume"] == ["owned"]
    service.wrong_create_id = False
    service.foreign_on_cleanup = foreign_field
    deletes_before = sum(action == "DeleteVolume" for action, _, _ in service.events)
    with pytest.raises(AssertionError):
        asyncio.run(control["owned_volume"](control["Calls"](sdk, "sync", io.StringIO())))
    assert service.rows["Volume"][foreign_field] == "unrelated"
    assert sum(action == "DeleteVolume" for action, _, _ in service.events) == deletes_before


@pytest.mark.parametrize("outcome", [(409, "IdempotencyInProgress"), (422, "IdempotencyOutcomeUnknown")])
def test_reconcile_accepted_key_after_indeterminate_create_without_second_write(fixture, outcome):
    service, sdk, _ = fixture
    service.uncertain_create = outcome
    control = driver("control")
    calls = control["Calls"](sdk, "sync", io.StringIO())
    with pytest.raises(AssertionError):
        asyncio.run(control["owned_key"](calls))
    actions = [action for action, _, _ in service.events]
    assert calls.failed and not service.rows
    assert actions.count("CreateApiKey") == actions.count("DeleteApiKey") == 1
    assert actions[-3:] == ["DeleteApiKey", "DescribeApiKey", "ListApiKeys"]


def test_definitive_create_rejection_leaves_concurrent_same_name_untouched(fixture):
    service, sdk, _ = fixture
    service.uncertain_create = (409, "AlreadyExists")
    control = driver("control")
    with pytest.raises(AssertionError):
        asyncio.run(control["owned_volume"](control["Calls"](sdk, "sync", io.StringIO())))
    assert set(service.rows) == {"Volume"}
    assert [action for action, _, _ in service.events] == ["ListVolumes", "CreateVolume"]


@pytest.mark.parametrize("direction", ["sync", "async"])
@pytest.mark.parametrize("group", ["Team", "Template", "Snapshot"])
def test_other_control_lifecycles_over_signed_http(fixture, monkeypatch, group, direction):
    service, sdk, _ = fixture
    monkeypatch.setenv("SDK_ACCEPTANCE_OWNED_SANDBOX_ID", "s")
    monkeypatch.setenv("SDK_ACCEPTANCE_SNAPSHOT_NAME", "new-snapshot")
    async def no_wait(_):
        pass
    control = driver("control")
    monkeypatch.setattr(control["asyncio"], "sleep", no_wait)
    output = io.StringIO()
    calls = control["Calls"](sdk, direction, output)
    asyncio.run(control["owned_" + group.lower()](calls))
    records = [json.loads(line) for line in output.getvalue().splitlines()]
    assert not calls.failed and not service.rows and all(r["request_id_present"] for r in records)
    actions = [action for action, _, _ in service.events]
    assert actions.count("Create" + group) == actions.count("Delete" + group) == 1
    if group == "Team":
        assert actions.count("UpdateTeam") == actions.count("UpdateTeamQuota") == actions.count("DeleteTeamQuota") == 1
        assert "ListQuota" in actions and actions.index("DeleteTeamQuota") < actions.index("DeleteTeam")
    elif group == "Template":
        assert actions.count("UpdateTemplate") == 1
    else:
        assert any(r["stage"] == "available" for r in records)


@pytest.mark.parametrize("group", ["Team", "Template"])
def test_old_scenarios_do_not_adopt_after_definite_create_conflict(fixture, group):
    service, sdk, _ = fixture
    service.uncertain_create = (409, "AlreadyExists")
    control = driver("control")
    calls = control["Calls"](sdk, "sync", io.StringIO())
    with pytest.raises(RuntimeError, match="service rejected"):
        asyncio.run(control["owned_" + group.lower()](calls))
    assert set(service.rows) == {group}
    assert [action for action, _, _ in service.events] == ["List" + group + "s", "Create" + group]


@pytest.mark.parametrize("status,code", [(409, "AlreadyExists"), (422, "IdempotencyOutcomeUnknown")])
@pytest.mark.parametrize("existing", [False, True])
def test_unconfirmed_quota_preserves_existing_quota_and_its_team(fixture, status, code, existing):
    service, sdk, _ = fixture
    service.quota_failure = (status, code, existing)
    control = driver("control")
    calls = control["Calls"](sdk, "sync", io.StringIO())
    with pytest.raises(RuntimeError, match="quota update was not confirmed"):
        asyncio.run(control["owned_team"](calls))
    actions = [action for action, _, _ in service.events]
    assert calls.failed and actions.count("UpdateTeamQuota") == 1 and "DeleteTeamQuota" not in actions
    assert actions.count("DeleteTeam") == (0 if existing else 1)
    assert set(service.rows) == ({"Team", "Quota"} if existing else set())
    if existing:
        records = [json.loads(line) for line in calls.report.getvalue().splitlines()]
        assert records[-1]["test_team_name"] == service.rows["Team"]["name"]


def test_foreign_team_receipt_leads_only_to_cleanup_of_the_owned_team(fixture):
    service, sdk, _ = fixture
    service.wrong_create_id = True
    control = driver("control")
    with pytest.raises(AssertionError):
        asyncio.run(control["owned_team"](control["Calls"](sdk, "sync", io.StringIO())))
    deleted = [urlsplit(path).path.split("/")[-1] for action, path, _ in service.events if action == "DeleteTeam"]
    assert not service.rows and deleted == ["owned"]


def test_list_request_id_is_optional_on_six_pages_and_required_on_sandbox(fixture):
    service, sdk, _ = fixture
    service.omit_request_id = True
    control = driver("control")
    for group in ("Team", "Quota", "Template", "ApiKey", "Volume", "Snapshot", "Sandbox"):
        output = io.StringIO()
        calls = control["Calls"](sdk, "sync", output)
        scope = {} if group in ("Team", "Quota") else {"team_id": "t"}
        rows = asyncio.run(calls.call(group + ".list", **scope))
        reported = json.loads(output.getvalue())
        assert reported["request_id_present"] is False
        if group == "Sandbox":
            assert rows is None and calls.failed
        else:
            assert rows == [] and not calls.failed


@pytest.mark.parametrize("wrong_receipt", [False, True])
def test_snapshot_waits_for_availability_and_deletes_only_the_verified_id(fixture, monkeypatch, wrong_receipt):
    service, sdk, _ = fixture
    service.wrong_create_id = wrong_receipt
    monkeypatch.setenv("SDK_ACCEPTANCE_OWNED_SANDBOX_ID", "s")
    monkeypatch.setenv("SDK_ACCEPTANCE_SNAPSHOT_NAME", "unique")
    control = driver("control")
    async def no_wait(_):
        pass
    monkeypatch.setattr(control["asyncio"], "sleep", no_wait)
    out = io.StringIO()
    operation = control["owned_snapshot"](control["Calls"](sdk, "sync", out))
    if wrong_receipt:
        with pytest.raises(AssertionError):
            asyncio.run(operation)
    else:
        asyncio.run(operation)
        assert any(json.loads(row)["stage"] == "available" for row in out.getvalue().splitlines())
    assert not service.rows
    removed = [urlsplit(path).path.split("/")[-1] for a, path, _ in service.events if a == "DeleteSnapshot"]
    assert removed == ["owned"]


@pytest.mark.parametrize("direction", ["sync", "async"])
def test_invalid_version_preflight_and_key_authorization_issue_zero_writes(fixture, direction):
    service, client, origin = fixture
    service.invalid_version = True
    control = driver("control")
    for group in ("owned_key", "owned_volume"):
        with pytest.raises(AssertionError):
            asyncio.run(control[group](control["Calls"](client, direction, io.StringIO())))
    with pytest.raises(ValueError, match="confirm-long-lived"):
        asyncio.run(control["main"](SimpleNamespace(owned_api_key=True, confirm_long_lived_key_changes=False)))
    sandbox = driver("target_sandbox")["main"]
    sandbox.__globals__["data_plugin"] = lambda: None
    sandbox.__globals__["AgentSandbox"] = lambda **_: client
    args = SimpleNamespace(endpoint=origin, team_id="t", template_id="tpl", mode=direction,
                           envd_version=None, envd_origin=None, exercise_lifecycle=True, exercise_l4=True)
    with pytest.raises(CloudApiError) as failure:
        asyncio.run(sandbox(args))
    assert (failure.value.status_code, failure.value.code) == (400, "InvalidVersion")
    assert [action for action, _, _ in service.events] == ["ListApiKeys", "ListVolumes", "ListSandboxes"]


@pytest.mark.parametrize("direction", ["sync", "async"])
def test_sandbox_update_pause_and_l4_use_real_control_and_tcp(fixture, monkeypatch, direction, capsys):
    service, client, origin = fixture
    main = driver("target_sandbox")["main"]
    main.__globals__["AgentSandbox"] = lambda **_: client
    files = {}
    def write(path, value):
        files[path] = value
    def read(path, *, format):
        assert format == "bytes"
        return files[path]

    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        listener.settimeout(3)
        service.tcp_port = listener.getsockname()[1]
        threads = []
        def run(command, **options):
            if options.get("background"):
                args = shlex.split(command)
                assert args[:2] == ["python3", "-c"] and args[-2] == "18081"
                def respond():
                    with listener.accept()[0] as connection:
                        connection.sendall((args[-1] + "\n").encode())
                thread = Thread(target=respond)
                thread.start()
                threads.append(thread)
                return SimpleNamespace(pid=17)
            return SimpleNamespace(stdout="agent-sandbox-sdk", exit_code=0)
        class FixtureData:
            files = property(lambda _: SimpleNamespace(write=write, read=read))
            commands = property(lambda _: SimpleNamespace(run=run))

        class Local(FixtureData, SandboxHandle):
            pass

        class AsyncLocal(FixtureData, AsyncSandboxHandle):
            pass

        plugin = DataPlanePlugin(sync=Local, asynchronous=AsyncLocal, bind=lambda _: files, bind_async=lambda _: files)
        main.__globals__["data_plugin"] = lambda: plugin
        main.__globals__["AgentSandbox"] = lambda **kw: AgentSandbox(
            endpoint=origin, credential=client._transport._credential, data_plane=kw["data_plane"])
        args = SimpleNamespace(endpoint=origin, mode=direction, team_id="t", template_id="tpl",
                               envd_version=None, envd_origin=None, exercise_lifecycle=True, exercise_l4=True)
        asyncio.run(main(args))
        for thread in threads:
            thread.join()
    assert not service.rows
    actions = [action for action, _, _ in service.events]
    for action in ("UpdateSandbox", "PauseSandbox", "ConnectSandbox", "AllocateSandboxL4Endpoint", "DeleteSandbox"):
        assert actions.count(action) == 1
    assert actions[0] == "ListSandboxes" and actions[-3:] == ["GetSandbox", "DeleteSandbox", "GetSandbox"]
    create = next(body for action, _, body in service.events if action == "CreateSandbox")
    assert create["ingressVpcConfig"]["vpcId"] == "vpc-test"
    records = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert {r["method"] for r in records if r.get("request_id_present")} == {
        "Sandbox.list", "Sandbox.create", "Sandbox.update", "Sandbox.pause", "Sandbox.connect",
        "Sandbox.allocate_l4_endpoint", "Sandbox.kill"}
    assert next(r["cleanup"] for r in records if "cleanup" in r) == {
        "http": 404, "code": "SandboxNotFound", "request_id_present": True}

