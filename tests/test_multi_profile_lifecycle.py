"""Independent POP and Team-key service fixtures. These regressions run without cloud credentials."""

import asyncio
from collections import Counter
from copy import deepcopy
import inspect
import json
from threading import Lock
from types import SimpleNamespace

import httpx
import pytest

from agent_sandbox_sdk import AgentSandbox, CloudApiError, PreviewUnsupportedError, TemplateOperationIncomplete, UNSET
from agent_sandbox_sdk import _preview_control
from agent_sandbox_sdk._control import validate_native_request


TEAM = "team-test"
AUTH = {"team_id": TEAM}
SIZE = {"cpu": 1, "memory_size": 2048}
CREATE = {**AUTH, "build_config": {"image": "registry/image"}, "runtime_config": SIZE}
DOMAIN = "cn-hangzhou.e2b.fc.aliyuncs.com"


def run(value):
    return asyncio.run(value) if inspect.isawaitable(value) else value


class CloudStore:
    def __init__(self):
        self.rows = {}
        self.lock = Lock()

    def read(self, scope):
        with self.lock:
            return self.rows.get(scope, (0, b""))

    def compare_and_swap(self, scope, revision, value):
        with self.lock:
            if self.rows.get(scope, (0,))[0] != revision:
                return False
            self.rows[scope] = (revision + 1, value)
            return True


class Services:
    def __init__(self, asynchronous, monkeypatch):
        self.asynchronous = asynchronous
        self.store = CloudStore()
        self.templates = {}
        self.instances = {}
        self.writes = []
        self.launches = []
        self.errors = {}
        self.count = 0
        self.launch_override = {}
        transport = httpx.MockTransport(self.sandbox_http)
        monkeypatch.setattr(_preview_control, "httpx", SimpleNamespace(
            Request=httpx.Request, Client=lambda **kw: httpx.Client(transport=transport, **kw),
            AsyncClient=lambda **kw: httpx.AsyncClient(transport=transport, **kw)))

    def make_client(self, *, store=True, with_ram=False):
        api = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com", api_key="fixture-key", api_key_team_id=TEAM,
                           credential=SimpleNamespace() if with_ram else None,
                           template_profile_store=self.store if store else None)

        async def request_async(*args, **kwargs):
            return self.pop(*args, **kwargs)

        api._transport.request = self.pop
        api._transport.request_async = request_async
        prefix = "Async" if self.asynchronous else ""
        return getattr(api, prefix + "Template"), getattr(api, prefix + "Sandbox")

    def pop(self, action, *, path, query, body, **unused):
        validate_native_request(action, path, query, body)
        key = path.get("templateID") or (body["name"] if action == "CreateTemplate" else "")
        if action in ("CreateTemplate", "UpdateTemplate", "DeleteTemplate"):
            self.writes.append((action, key))
        error = self.errors.get((action, key))
        if error:
            if isinstance(error, Exception):
                raise error
            return error
        meta = {"x-acs-request-id": "req-fixture"}
        receipt = {"code": "200", "message": "success", "requestId": "req-fixture"}
        if action == "CreateTemplate":
            self.count += 1
            physical = f"t-{self.count}"
            row = {"templateID": physical, "status": {"state": "ready"}, **deepcopy(body)}
            if "resourceTags" in row:
                row["resourceTags"] = [{"tagKey": tag["key"], "tagValue": tag["value"]} for tag in row["resourceTags"]]
            self.templates[physical] = row
            return 200, meta, {**receipt, "templateID": physical}
        if action == "ListTemplates":
            assert query["teamID"] == TEAM
            candidates = list(self.templates.values())
            for tag in query.get("resourceTags", ()):
                candidates = [r for r in candidates if any(
                    ("key" not in tag or tag["key"] == t["tagKey"]) and ("value" not in tag or tag["value"] == t["tagValue"])
                    for t in r.get("resourceTags", []))]
            rows, token = self.page(candidates, query.get("nextToken"), query["maxResults"])
            return 200, meta, {"templates": rows, **({"nextToken": token} if token else {})}
        assert query["teamID"] == TEAM
        if key not in self.templates:
            return 404, meta, {"code": "TemplateNotFound"}
        if action == "GetTemplate":
            return 200, meta, self.templates[key]
        if action == "UpdateTemplate":
            self.templates[key]["runtimeConfig"].update(deepcopy(body.get("runtimeConfig", {})))
            return 200, meta, {**receipt, "templateID": key}
        assert action == "DeleteTemplate"
        del self.templates[key]
        return 200, meta, receipt

    @staticmethod
    def page(rows, token, limit):
        start = int(token or 0)
        end = start + limit
        return rows[start:end], str(end) if end < len(rows) else None

    def sandbox_http(self, req):
        assert req.headers["X-API-Key"] == "fixture-key"
        if req.url.path == "/v2/sandboxes":
            rows, token = self.page(list(self.instances.values()), req.url.params.get("nextToken"),
                                    int(req.url.params["limit"]))
            return httpx.Response(200, json=rows, headers={"x-next-token": token} if token else {})
        if req.url.path == "/sandboxes":
            data = json.loads(req.content)
            assert "cpu" not in data and "memorySize" not in data
            physical = data["templateID"]
            self.launches.append(physical)
            sid = f"s-{len(self.launches)}"
            rt = self.templates[physical]["runtimeConfig"]
            self.instances[sid] = {"sandboxID": sid, "templateID": self.templates[physical]["name"],
                                   "metadata": data.get("metadata", {}),
                                   "state": "running", "cpuCount": rt["cpu"], "memoryMB": rt["memorySize"]}
        else:
            sid = req.url.path.split("/")[2]
        row = self.instances[sid]
        value = {**row, "envdVersion": "0.6.1", "envdAccessToken": "fixture-instance", "domain": DOMAIN}
        if req.url.path == "/sandboxes":
            value.update(self.launch_override)
        return httpx.Response(201 if req.url.path == "/sandboxes" else 200, json=value)


@pytest.fixture(params=(False, True), ids=("sync", "async"))
def cloud(request, monkeypatch):
    monkeypatch.delenv("AGENT_SANDBOX_TEMPLATE_PROFILES_FILE", raising=False)
    return Services(request.param, monkeypatch)


def items(page):
    result = []
    while page.has_next:
        result += run(page.next_items())
    return result


def test_managed_template_end_to_end_with_fresh_clients(cloud):
    tpl, sb = cloud.make_client()
    assert run(tpl.create("reports", client_token="alpha", **CREATE)).template.template_id == "t-1"
    assert len(cloud.writes) == 4
    assert run(tpl.create("reports", client_token="alpha", **CREATE)).template.template_id == "t-1"
    assert len(cloud.writes) == 4
    assert [(r["name"], r["runtimeConfig"]["cpu"], r["runtimeConfig"]["memorySize"])
            for r in cloud.templates.values()] == [
        ("abx_reports_1_2048_d", 1, 2048), ("abx_reports_2_4096", 2, 4096),
        ("abx_reports_4_8192", 4, 8192), ("abx_reports_8_16384", 8, 16384)]
    # Another machine has only the same cloud store and its own client.
    other, remote = cloud.make_client()
    info = run(other.get_info("t-3", **AUTH)).template
    assert (info.name, info.template_id, info.management.state) == ("reports", "t-1", "active")
    assert [(p.cpu, p.memory_size, p.template_id, p.status.state) for p in info.profiles] == [
        (1, 2048, "t-1", "ready"), (2, 4096, "t-2", "ready"),
        (4, 8192, "t-3", "ready"), (8, 16384, "t-4", "ready")]
    assert run(other.resolve_id("t-3", **AUTH)) == "t-1"
    assert run(other.resolve_id("t-1", cpu=4, **AUTH)) == "t-3"
    assert run(other.resolve_id("t-1", memory_size=16384, **AUTH)) == "t-4"

    run(other.create("ordinary", **AUTH, build_config={"image": "base"}))
    run(other.create("layer", **AUTH, template_type="layer", build_config={"image": "base"}))
    assert [r.name for r in items(other.list(**AUTH, max_results=1))] == ["reports", "ordinary", "layer"]
    with pytest.raises(ValueError, match="no matching"):
        run(sb.create("t-4", cpu=16, **AUTH))
    assert not cloud.launches
    selected = run(sb.create("t-1", cpu=4, memory_size=8192, **AUTH))
    default = run(sb.create("t-4", **AUTH))
    named = run(remote.create(template_name="reports", memory_size=16384, **AUTH))
    assert cloud.launches == ["t-3", "t-1", "t-4"]
    for handle in (selected, default, named):
        assert (handle.result.sandbox.template_id, handle.result.sandbox.template_name) == ("t-1", "reports")
    assert run(remote.connect(selected.sandbox_id, **AUTH)).result.sandbox.template_id == "t-1"
    assert run(remote.get_info(selected.sandbox_id, **AUTH)).template_id == "t-1"
    cloud.instances["other"] = {"sandboxID":"other", "templateID":"completely-unrelated", "state":"running"}
    assert [r.sandbox_id for r in items(remote.list(template_id="t-3", **AUTH, max_results=1))] == ["s-1", "s-2", "s-3"]
    cloud.instances["other"]["templateID"] = "abx_reports_4_8192"
    with pytest.raises(PreviewUnsupportedError, match="original template"):
        items(remote.list(template_id="t-1", **AUTH))
    with pytest.raises(ValueError, match="keeps the CPU"):
        run(other.update("t-1", **AUTH, runtime_config={"cpu": 8}))
    run(other.update("t-2", **AUTH, runtime_config={"disk_size": 7168}))
    assert [cloud.templates[f"t-{i}"]["runtimeConfig"]["diskSize"] for i in (1,2,3,4)] == [7168] * 4
    assert dict(run(other.delete("t-2", **AUTH))) == {"code":"200", "message":"success","request_id":"req-fixture"}
    assert [k for action,k in cloud.writes if action == "DeleteTemplate"] == ["t-2","t-3","t-4","t-1"]
    with pytest.raises(CloudApiError) as rejected:
        run(tpl.get_info("t-3", **AUTH))
    assert rejected.value.status_code == 404
    assert run(remote.connect(selected.sandbox_id, **AUTH)).result.sandbox.template_id == "t-1"
    assert {r["name"] for r in cloud.templates.values()} == {"ordinary", "layer"}


def test_partial_delete_never_deletes_a_same_name_replacement(cloud):
    tpl, _ = cloud.make_client()
    run(tpl.create("partial", **CREATE))
    error = 409, {"x-acs-request-id":"blocked-request"}, {"code":"TemplateInUse"}
    cloud.errors[("DeleteTemplate","t-3")] = cloud.errors[("DeleteTemplate","t-4")] = error
    with pytest.raises(TemplateOperationIncomplete) as partial:
        run(tpl.delete("t-1", **AUTH))
    assert [p.operation_state for p in partial.value.members] == ["pending","done","failed","failed"]
    error_info = partial.value.members[2].error
    assert (error_info.code, error_info.request_id) == ("TemplateInUse", "blocked-request")
    foreign = {"templateID":"new-id", "teamID":TEAM, "name":"abx_partial_2_4096",
               "runtimeConfig":{"cpu":2,"memorySize":4096,"sandboxConfig":{"generation":2}}}
    cloud.templates["new-id"] = foreign
    other, _ = cloud.make_client()
    assert run(other.get_info("t-2", **AUTH)).template.management.state == "deleting"
    assert run(other.get_info("new-id", **AUTH)).template.profiles is UNSET
    with pytest.raises(ValueError, match="deleting"):
        run(other.resolve_id("t-2", **AUTH))
    cloud.errors.clear()
    op = run(other.get_operation(partial.value.operation_id, **AUTH))
    run(op.resume())
    assert list(cloud.templates) == ["new-id"]
    run(other.delete("t-2", **AUTH))
    assert Counter(k for a,k in cloud.writes if a == "DeleteTemplate") == {"t-1":1,"t-2":1,"t-3":2,"t-4":2}


def test_rejected_write_build_failure_and_unknown_write_have_distinct_recovery(cloud):
    tpl, sb = cloud.make_client()
    cloud.errors[("CreateTemplate", "abx_retry_4_8192")] = (409, {}, {"code":"Conflict"})
    with pytest.raises(TemplateOperationIncomplete) as partial:
        run(tpl.create("retry", client_token="r", **CREATE))
    assert [p.operation_state for p in partial.value.members] == ["done","done","failed","done"]
    assert items(tpl.list(**AUTH, max_results=1)) == []
    del cloud.errors[("CreateTemplate", "abx_retry_4_8192")]
    other, _ = cloud.make_client()
    run(run(other.get_operation(client_token="r", **AUTH)).resume())
    cloud.templates["t-2"]["status"] = {"state":"error","reason":{"message":"build failed"}}
    info = run(other.get_info("t-2",**AUTH)).template
    assert info.profiles[1].status.reason.message == "build failed"
    with pytest.raises(ValueError, match="error"):
        run(sb.create("t-1", **AUTH))
    assert not cloud.launches
    assert Counter(k for a,k in cloud.writes if a == "CreateTemplate")["abx_retry_4_8192"] == 2

    cloud.errors[("CreateTemplate", "abx_unknown_1_2048_d")] = httpx.ReadTimeout("simulated lost receipt")
    with pytest.raises(TemplateOperationIncomplete) as missing:
        run(tpl.create("unknown", client_token="u", **CREATE))
    assert missing.value.members[0].operation_state == "unknown"
    with pytest.raises(TemplateOperationIncomplete):
        run(run(other.get_operation(client_token="u", **AUTH)).resume())
    assert cloud.writes.count(("CreateTemplate","abx_unknown_1_2048_d")) == 1
    with pytest.raises(ValueError):
        run(run(other.get_operation(client_token="u", **AUTH)).cancel())


def test_old_unmarked_profile_names_stay_protected_without_original_store(cloud):
    tpl, _ = cloud.make_client(store=False)
    other, _ = cloud.make_client()
    run(other.create("reports", **CREATE))
    for method, args in ((tpl.delete, {}), (tpl.update, {"runtime_config":{"disk_size": 7168}})):
        with pytest.raises(PreviewUnsupportedError, match="membership"):
            run(method("t-3", **AUTH, **args))
    assert len(cloud.writes) == 4


def test_unconfirmed_delete_can_be_inspected_and_cannot_be_replayed(cloud):
    tpl, sb = cloud.make_client()
    run(tpl.create("ambiguous", **CREATE))
    cloud.errors[("DeleteTemplate", "t-2")] = (200, {}, {})
    with pytest.raises(TemplateOperationIncomplete) as partial:
        run(tpl.delete("t-1", **AUTH))
    assert partial.value.members[1].operation_state == "unknown"
    # A lost acknowledgement followed by absence does not prove that our call deleted it.
    del cloud.templates["t-2"]
    fresh, _ = cloud.make_client()
    info = run(fresh.get_info("t-2", **AUTH)).template
    assert info.template_id == "t-1" and info.profiles[1].status is UNSET
    assert info.management.state == "deleting" and info.profiles[1].operation_state == "unknown"
    with pytest.raises(ValueError, match="deleting"):
        run(sb.create("t-1", **AUTH))
    with pytest.raises(TemplateOperationIncomplete):
        run(run(fresh.get_operation(partial.value.operation_id, **AUTH)).resume())
    assert cloud.writes.count(("DeleteTemplate","t-2")) == 1 and not cloud.launches


def test_cancel_incomplete_default_creation_without_manufacturing_a_delete_receipt(cloud):
    tpl, _ = cloud.make_client()
    cloud.errors[("CreateTemplate","abx_abort_1_2048_d")] = (400,{},{"code":"InvalidSize"})
    with pytest.raises(TemplateOperationIncomplete) as partial:
        run(tpl.create("abort", client_token="idempotency", **CREATE))
    assert partial.value.members[0].template_id is UNSET
    fresh, _ = cloud.make_client()
    op = run(fresh.get_operation(client_token="idempotency", **AUTH))
    assert run(op.cancel()) is None
    assert not any(action == "DeleteTemplate" for action, _ in cloud.writes)
    assert run(fresh.get_operation(client_token="idempotency", **AUTH)).state == "cancelled"
    assert items(fresh.list(**AUTH)) == []


def test_conflicting_actual_size_partial_update_and_uncertain_hidden_name(cloud):
    tpl, sb = cloud.make_client()
    run(tpl.create("drift", **CREATE))
    cloud.templates["t-3"]["runtimeConfig"]["memorySize"] = 9216
    with pytest.raises(ValueError, match="registered size"):
        run(sb.create("t-1", **AUTH))
    assert not cloud.launches
    cloud.templates["t-3"]["runtimeConfig"]["memorySize"] = 8192
    cloud.errors[("UpdateTemplate","t-2")] = (409,{},{"code":"BuildBusy"})
    with pytest.raises(TemplateOperationIncomplete) as update:
        run(tpl.update("t-3", **AUTH, runtime_config={"disk_size": 8192}))
    assert [p.operation_state for p in update.value.members] == ["done","failed","done","done"]
    assert run(tpl.get_info("t-1", **AUTH)).template.management.state == "updating"
    with pytest.raises(ValueError, match="updating"):
        run(sb.create("t-1", **AUTH))
    cloud.errors.clear()
    run(run(tpl.get_operation(update.value.operation_id, **AUTH)).resume())
    assert Counter(k for a,k in cloud.writes if a == "UpdateTemplate") == {"t-1":1,"t-2":2,"t-3":1,"t-4":1}

    cloud.errors[("CreateTemplate","abx_lost_1_2048_d")] = httpx.ReadTimeout("lost")
    with pytest.raises(TemplateOperationIncomplete):
        run(tpl.create("lost", **CREATE))
    # The service exposes the resource now. A matching physical name alone never confers ownership.
    cloud.templates["new"] = {**cloud.templates["t-1"],"templateID":"new","name":"abx_lost_1_2048_d"}
    with pytest.raises(PreviewUnsupportedError, match="unconfirmed"):
        run(tpl.delete("new", **AUTH))
    assert "new" in cloud.templates


def test_reused_sandbox_id_with_a_different_cloud_source_is_not_attributed(cloud):
    tpl, sb = cloud.make_client()
    run(tpl.create("source", **CREATE))
    handle = run(sb.create("t-1", **AUTH, cpu=4))
    cloud.instances[handle.sandbox_id]["templateID"] = "unrelated-original"
    _, fresh = cloud.make_client()
    assert run(fresh.get_info(handle.sandbox_id, **AUTH)).template_id == "unrelated-original"
    assert run(fresh.connect(handle.sandbox_id, **AUTH)).result.sandbox.template_id == "unrelated-original"
    with pytest.raises(PreviewUnsupportedError, match="disagrees"):
        items(fresh.list(template_id="t-1", **AUTH))


def test_registry_orders_races_and_remembers_immutable_instance_origins():
    from concurrent.futures import ThreadPoolExecutor
    from agent_sandbox_sdk._profile_registry import ProfileRegistry, ProfileConflictError

    store = CloudStore()
    first = ProfileRegistry(store, 'sandbox.example', 'a')
    second = ProfileRegistry(store, 'https://SANDBOX.example:443/', 'a')
    members = [dict(cpu=2, memory_size=4096, cloud_name='abx_report_2_4096_d')]
    def reserve(pair):
        registry, token = pair
        try:
            return registry.begin_create('report', token, {'name':'report'}, members)
        except ProfileConflictError:
            return None

    with ThreadPoolExecutor(2) as pool:
        records = list(pool.map(reserve, [(first, 'one'), (second, 'two')]))
    family, = [f for f in records if f is not None]
    fid, create, token = family['id'], family['operation_id'], family['token']
    rev = store.read(first.scope)[0]
    assert second.begin_create('report', token, {'name':'report'}, members)['id'] == fid
    assert store.read(first.scope)[0] == rev
    with pytest.raises(ProfileConflictError):
        first.begin_create('report', token, {'name':'other'}, members)
    assert second.claim(fid, create, 0)
    with pytest.raises(ProfileConflictError):
        first.claim(fid, create, 0)
    first.finish(fid, create, 0, 'done', 'old-id', {'http_status':'200'})
    second.check_launch(fid, create)
    removal = second.begin_change(fid, 'delete', {})
    assert first.lookup(operation_id=create) is None and first.lookup(client_token=token) is None
    with pytest.raises(ProfileConflictError):
        first.check_launch(fid, create)
    assert first.claim(fid, removal['operation_id'], 0)
    first.finish(fid, removal['operation_id'], 0, 'done', 'old-id', {'http_status':'200'})
    reg_before = store.read(first.scope)
    second.record_instance(fid, 'old-id', 'sandbox-a')
    first.record_instance(fid, 'old-id', 'sandbox-a')
    assert store.read(first.scope) == reg_before
    replacement = second.begin_create('report','new-token',{'name':'report'},members)
    new = replacement['id']
    first.claim(new, new, 0)
    first.finish(new, new, 0, 'done','new-id')
    with pytest.raises(ProfileConflictError):
        first.record_instance(new, 'new-id','sandbox-a')
    assert second.instances(['sandbox-a','missing']) == {'sandbox-a': {
        'default_id':'old-id','physical_id':'old-id','name':'report','family_id':fid,
        'physical_name':'abx_report_2_4096_d'}}
    assert ProfileRegistry(store,'sandbox.example','b').instance('sandbox-a') is None

@pytest.mark.parametrize("store", [True, False])
def test_inconsistent_creation_exposes_sandbox_id_without_recording_a_false_source(cloud, store):
    tpl, sb = cloud.make_client(store=store)
    run(tpl.create("mismatch", **CREATE))
    cloud.launch_override["templateID"] = "unrelated"
    with pytest.raises(TemplateOperationIncomplete) as mismatch:
        run(sb.create("t-1", **AUTH, cpu=4))
    assert mismatch.value.sandbox_id == "s-1" and cloud.launches == ["t-3"]
    result = run(sb.get_info("s-1", **AUTH))
    if store:
        assert result.template_name is UNSET
        with pytest.raises(PreviewUnsupportedError, match="original template"):
            items(sb.list(template_id="t-1", **AUTH))
    else:
        # The later independent GetSandbox reports the original selected template.
        assert result.template_name == "mismatch"
        assert items(sb.list(template_id="t-1", **AUTH))[0].sandbox_id == "s-1"


def test_resume_rechecks_current_ram_read_permission_before_any_mutation(cloud):
    tpl, _ = cloud.make_client()
    cloud.errors[("CreateTemplate", "abx_revoked_4_8192")] = (409, {}, {"code":"Conflict"})
    with pytest.raises(TemplateOperationIncomplete) as failed:
        run(tpl.create("revoked", **CREATE))
    op = run(tpl.get_operation(failed.value.operation_id, **AUTH))
    original_writes = list(cloud.writes)
    cloud.errors[("ListTemplates", "")] = (403, {}, {"code":"Forbidden"})
    for method in (op.resume, op.cancel):
        with pytest.raises(CloudApiError) as refused:
            run(method())
        assert refused.value.status_code == 403
    assert cloud.writes == original_writes


def test_opaque_physical_id_from_a_lost_create_receipt_cannot_be_used_to_launch(cloud):
    tpl, sb = cloud.make_client()
    cloud.errors[("CreateTemplate", "abx_late_1_2048_d")] = httpx.ReadTimeout("lost")
    with pytest.raises(TemplateOperationIncomplete):
        run(tpl.create("late", **CREATE))
    cloud.templates["uncertain-id"] = {"name":"abx_late_1_2048_d", "templateID":"uncertain-id",
        "teamID":TEAM, "status":{"state":"ready"}, "runtimeConfig":{"cpu":1,"memorySize":2048,"sandboxConfig":{"generation":2}}}
    for params in ({}, {"cpu": 1}):
        with pytest.raises(PreviewUnsupportedError, match="unconfirmed"):
            run(sb.create("uncertain-id", **AUTH, **params))
    with pytest.raises(PreviewUnsupportedError, match="unconfirmed"):
        run(tpl.resolve_id("uncertain-id", **AUTH))
    assert cloud.launches == []


def test_unconfirmed_last_delete_remains_queryable_by_original_id(cloud):
    tpl, _ = cloud.make_client()
    run(tpl.create("last", **CREATE))
    cloud.errors[("DeleteTemplate", "t-1")] = (200, {}, {})
    with pytest.raises(TemplateOperationIncomplete):
        run(tpl.delete("t-1", **AUTH))
    del cloud.templates["t-1"]
    info = run(tpl.get_info("t-3", **AUTH)).template
    assert info.template_id == "t-1" and info.management.state == "deleting"
    assert info.runtime_config is UNSET
    assert [m.operation_state for m in info.profiles] == ["unknown", "done", "done", "done"]
    assert all(m.status is UNSET for m in info.profiles)


def test_resolve_updates_and_a_present_template_whose_status_is_missing(cloud):
    tpl, _ = cloud.make_client()
    run(tpl.create("resolve", **CREATE))
    del cloud.templates["t-2"]["status"]
    assert run(tpl.resolve_id("t-1", **AUTH, cpu=2)) == "t-2"
    cloud.errors[("UpdateTemplate","t-3")] = (409, {}, {"code": "Conflict"})
    with pytest.raises(TemplateOperationIncomplete):
        run(tpl.update("t-1", **AUTH, runtime_config={"disk_size": 8192}))
    assert run(tpl.resolve_id("t-1", **AUTH, cpu=2)) == "t-2"

def test_registration_failure_preserves_acknowledged_physical_id_and_uncertainty(cloud):
    tpl, _ = cloud.make_client()
    cas = cloud.store.compare_and_swap

    def lose_receipt(scope, revision, data):
        state = json.loads(data)
        f, = state["families"].values()
        if f["members"][0]["operation_state"] == "done":
            raise TimeoutError("could not save template receipt")
        return cas(scope, revision, data)

    cloud.store.compare_and_swap = lose_receipt
    with pytest.raises(TemplateOperationIncomplete) as missing:
        run(tpl.create("receipt", **CREATE))
    assert missing.value.template_id == "t-1"
    assert missing.value.members[0].template_id == "t-1"
    assert missing.value.members[0].operation_state == "unknown"
    assert cloud.writes == [("CreateTemplate", "abx_receipt_1_2048_d")]


def test_native_profile_lifecycle_across_clients_without_a_store(cloud):
    tpl, _ = cloud.make_client(store=False)
    tags = [{"tag_key":"owner", "tag_value":"qa"}]
    created = run(tpl.create("reports", resource_tags=tags, **CREATE)).template
    reader, sb = cloud.make_client(store=False, with_ram=True)
    info = run(reader.get_info("t-3", **AUTH)).template
    assert (created.template_id, info.name, info.template_id) == ("t-1", "reports", "t-1")
    assert [(p.cpu, p.memory_size) for p in info.profiles] == [(1,2048),(2,4096),(4,8192),(8,16384)]
    assert [(t.tag_key, t.tag_value) for t in info.resource_tags] == [("owner","qa")]
    assert info.management.operation_id is UNSET
    assert run(reader.resolve_id("t-3", **AUTH)) == "t-1"
    assert run(reader.resolve_id("t-1", cpu=4, **AUTH)) == "t-3"
    other = run(tpl.create("single", **AUTH, build_config={"image":"base"})).template
    assert [(t.name,t.template_id) for t in items(reader.list(**AUTH, max_results=1))] == [
        ("reports","t-1"), ("single",other.template_id)]
    assert [t.name for t in items(reader.list(**AUTH, resource_tags=tags))] == ["reports"]
    cloud.templates["t-2"]["resourceTags"] = [t for t in cloud.templates["t-2"]["resourceTags"] if t["tagKey"] != "owner"]
    assert not items(reader.list(**AUTH, resource_tags=tags))
    default = run(sb.create("t-3", **AUTH))
    other_size = run(sb.create(template_name="reports", cpu=4, memory_size=8192, metadata={"user":"value"}, **AUTH))
    assert cloud.launches == ["t-1", "t-3"]
    assert default.result.sandbox.template_id == other_size.result.sandbox.template_id == "t-1"
    assert other_size.result.sandbox.metadata == {"user":"value"}
    assert run(sb.connect(other_size.sandbox_id, **AUTH)).result.sandbox.template_id == "t-1"
    observed = run(sb.get_info(other_size.sandbox_id, **AUTH))
    assert (observed.template_id, observed.cpu, observed.extra_fields["memoryMB"]) == ("t-1", 4, 8192)
    assert observed.memory_size is UNSET
    assert {r.sandbox_id for r in items(sb.list(template_id="t-3", **AUTH))} == {default.sandbox_id, other_size.sandbox_id}
    run(reader.update("t-3", runtime_config={"disk_size": 7168}, **AUTH))
    assert all(cloud.templates[pid]["runtimeConfig"]["diskSize"] == 7168 for pid in ("t-1","t-2","t-3","t-4"))
    run(reader.delete("t-3", **AUTH))
    assert cloud.writes[-4:] == [("DeleteTemplate", f"t-{i}") for i in (2,3,4,1)]
    assert set(cloud.templates) == {other.template_id}


def test_native_partial_delete_only_touches_same_batch_and_original_ids(cloud):
    tpl, _ = cloud.make_client(store=False, with_ram=True)
    run(tpl.create("partial", **CREATE))
    for pid in ("t-3","t-4"):
        cloud.errors[("DeleteTemplate", pid)] = (409, {"x-acs-request-id":"busy"}, {"code":"TemplateInUse"})
    with pytest.raises(TemplateOperationIncomplete) as partial:
        run(tpl.delete("t-3", **AUTH))
    assert partial.value.template_id == "t-1" and partial.value.operation_id is None
    assert [p.operation_state for p in partial.value.members] == ["pending","done","failed","failed"]
    assert partial.value.members[2].error.code == "TemplateInUse"
    assert partial.value.members[2].error.request_id == "busy"
    other, _ = cloud.make_client(store=False)
    with pytest.raises(CloudApiError) as gone:
        run(other.get_info("t-2", **AUTH))
    assert gone.value.code == "TemplateNotFound"
    before = run(other.get_info("t-1", **AUTH)).template
    assert before.management.state == "incomplete"
    assert before.profiles[1].template_id is UNSET
    unrelated = deepcopy(cloud.templates["t-3"])
    unrelated.update(templateID="new-id", name="abx_partial_2_4096", resourceTags=[])
    cloud.templates["new-id"] = unrelated
    cloud.errors.clear()
    with pytest.raises(TemplateOperationIncomplete) as replaced:
        run(other.delete("t-1", **AUTH))
    assert replaced.value.members[1].error.code == "TemplateIdentityConflict"
    assert "t-1" in cloud.templates and "new-id" in cloud.templates
    del cloud.templates["new-id"]
    run(other.delete("t-1", **AUTH))
    assert not cloud.templates
    assert cloud.writes.count(("DeleteTemplate","t-2")) == 1
    assert cloud.writes.count(("DeleteTemplate","new-id")) == 0


def test_native_create_failure_and_failure_after_creation_are_distinct(cloud):
    tpl, sb = cloud.make_client(store=False)
    with pytest.raises(PreviewUnsupportedError, match="idempotent"):
        run(tpl.create("profiles", client_token="same", **CREATE))
    with pytest.raises(ValueError, match="reserved"):
        run(tpl.create("profiles", resource_tags=[{"tag_key":"abx-profile-set", "tag_value":"bad"}], **CREATE))
    assert not cloud.writes
    cloud.errors[("CreateTemplate","abx_profiles_4_8192")] = httpx.ReadTimeout("lost after submission")
    with pytest.raises(TemplateOperationIncomplete) as partial:
        run(tpl.create("profiles", **CREATE))
    assert [m.operation_state for m in partial.value.members] == ["done","done","unknown","pending"]
    assert partial.value.template_id == "t-1"
    assert cloud.writes.count(("CreateTemplate","abx_profiles_4_8192")) == 1
    assert run(tpl.get_info("t-1", **AUTH)).template.management.state == "incomplete"
    with pytest.raises(ValueError, match="incomplete"):
        run(sb.create("t-1", cpu=1, **AUTH))
    run(tpl.delete("t-1", **AUTH))
    cloud.errors.clear()
    created = run(tpl.create("ready", **CREATE))
    cloud.templates[created.template.template_id]["status"]["state"] = "error"
    with pytest.raises(ValueError, match="error"):
        run(sb.create(created.template.template_id, cpu=4, **AUTH))
    assert cloud.launches == []


def test_native_instance_projection_requires_a_verified_template(cloud):
    tpl, sb = cloud.make_client(store=False, with_ram=True)
    run(tpl.create("source", **CREATE))
    created = run(sb.create("t-3", cpu=4, **AUTH))
    sid = created.sandbox_id
    cloud.instances[sid]["metadata"]["abx:profile-default"] = "wrong-id"
    info = run(sb.get_info(sid, **AUTH))
    assert info.template_id == "abx_source_4_8192" and info.metadata["abx:profile-default"] == "wrong-id"
    with pytest.raises(PreviewUnsupportedError, match="source"):
        items(sb.list(template_id="t-1", **AUTH))
    cloud.instances[sid]["metadata"] = {"abx:profile-name":"unrelated application value"}
    assert run(sb.get_info(sid, **AUTH)).metadata == cloud.instances[sid]["metadata"]
    with pytest.raises(ValueError, match="reserved"):
        run(sb.create("t-1", metadata={"abx:profile-physical":"fake"}, **AUTH))
    del cloud.instances[sid]["metadata"]
    assert run(sb.connect(sid, **AUTH)).result.sandbox.template_id == "abx_source_4_8192"


def test_profile_retry_only_for_temporary_reads(cloud, monkeypatch):
    import ssl
    from agent_sandbox_sdk import _profile_operations
    delays = []
    async def async_sleep(delay):
        delays.append(delay)
    monkeypatch.setattr(_profile_operations.time, "sleep", delays.append)
    monkeypatch.setattr(_profile_operations.asyncio, "sleep", async_sleep)
    tpl, _ = cloud.make_client(store=False)
    run(tpl.create("retries", **CREATE))
    error = (503, {"Retry-After":"3"}, {"code":"ServiceUnavailable"})
    cloud.errors[("GetTemplate","t-1")] = error
    with pytest.raises(CloudApiError):
        run(tpl.get_info("t-1", **AUTH))
    assert delays == [3,3]
    delays.clear()
    for status in (400,401,403,404,409,500):
        cloud.errors[("GetTemplate","t-1")] = (status, {}, {"code":"Refused"})
        with pytest.raises(CloudApiError):
            run(tpl.get_info("t-1", **AUTH))
    tls_error = httpx.ConnectError("bad certificate")
    tls_error.__cause__ = ssl.SSLCertVerificationError("invalid certificate")
    cloud.errors[("GetTemplate","t-1")] = tls_error
    with pytest.raises(CloudApiError):
        run(tpl.get_info("t-1", **AUTH))
    assert not delays
    cloud.errors[("GetTemplate","t-1")] = httpx.ReadTimeout("timeout")
    with pytest.raises(CloudApiError):
        run(tpl.get_info("t-1", **AUTH))
    assert delays == [1,2]
    delays.clear()
    cloud.errors[("GetTemplate","t-1")] = error
    with pytest.raises(CloudApiError):
        run(tpl.get_info("t-1", request_timeout=0.01, **AUTH))
    assert not delays


def test_delete_rechecks_missing_tagged_member_in_the_full_team_list(cloud):
    transport = cloud.pop
    tpl, _ = cloud.make_client(store=False)
    run(tpl.create("late", **CREATE))
    def tag_index_lags(action, **kwargs):
        status, headers, row = transport(action, **kwargs)
        if action == "ListTemplates" and kwargs["query"].get("resourceTags"):
            row["templates"] = [t for t in row["templates"] if t["templateID"] != "t-3"]
        return status, headers, row
    cloud.pop = tag_index_lags
    fresh, _ = cloud.make_client(store=False)
    run(fresh.delete("t-1", **AUTH))
    assert not cloud.templates
    assert cloud.writes[-4:] == [("DeleteTemplate", f"t-{i}") for i in (2,3,4,1)]


def test_no_explicit_credential_can_still_resolve_an_id_and_leaves_ordinary_metadata_alone(cloud):
    tpl, sb = cloud.make_client(store=False)
    run(tpl.create("from-default-creds", **CREATE))
    assert run(sb.create("t-3", **AUTH)).result.sandbox.template_id == "t-1"
    single = run(tpl.create("single", **AUTH, build_config={"image":"base"})).template.template_id
    cloud.templates[single]["runtimeConfig"].update(cpu=1, memorySize=2048)
    metadata = {"abx:profile-name":"ordinary user metadata"}
    assert run(sb.create(single, **AUTH, metadata=metadata)).result.sandbox.metadata == metadata
    with pytest.raises(PreviewUnsupportedError, match="single-size"):
        items(sb.list(template_id=single, **AUTH))


def test_native_sandbox_filter_consumes_one_service_page_per_call(cloud):
    tpl, sb = cloud.make_client(store=False)
    run(tpl.create("pages", **CREATE))
    cloud.instances["other"] = {"sandboxID": "other", "templateID": "base", "state": "running"}
    sid = run(sb.create("t-1", cpu=4, **AUTH)).sandbox_id
    pages = sb.list(template_id="t-1", max_results=1, **AUTH)
    assert run(pages.next_items()) == []
    assert pages.has_next and pages.next_token == "1"
    assert [s.sandbox_id for s in run(pages.next_items())] == [sid]
    assert not pages.has_next


def test_partial_create_reserves_its_visible_logical_name_across_different_sizes(cloud):
    tpl, _ = cloud.make_client(store=False)
    cloud.errors[("CreateTemplate", "abx_partial_2_4096")] = (409, {}, {"code": "Conflict"})
    with pytest.raises(TemplateOperationIncomplete):
        run(tpl.create("partial", **CREATE))
    prior = list(cloud.writes)
    with pytest.raises(ValueError, match="already in use"):
        run(tpl.create("partial", **{**CREATE, "runtime_config": {"cpu": 3, "memory_size": 6144}}))
    assert cloud.writes == prior


@pytest.mark.parametrize("action", ["update", "delete"])
def test_legacy_client_cannot_modify_one_size_of_a_native_template(cloud, action):
    native, _ = cloud.make_client(store=False)
    run(native.create("shared", **CREATE))
    legacy, _ = cloud.make_client()
    before = list(cloud.writes)
    fields = {"runtime_config": {"disk_size": 7168}} if action == "update" else {}
    with pytest.raises(PreviewUnsupportedError, match="without template_profile_store"):
        run(getattr(legacy, action)("t-3", **AUTH, **fields))
    assert cloud.writes == before
    assert set(cloud.templates) == {"t-1", "t-2", "t-3", "t-4"}


def test_name_lookup_skips_other_templates_with_damaged_metadata(cloud):
    tpl, sb = cloud.make_client(store=False)
    run(tpl.create("other", **CREATE))
    run(tpl.create("wanted", **CREATE))
    cloud.templates["t-1"]["resourceTags"][0]["tagValue"] = "bad"
    selected = run(sb.create(template_name="wanted", cpu=4, **AUTH))
    assert selected.result.sandbox.template_name == "wanted"
    assert cloud.launches == ["t-7"]
