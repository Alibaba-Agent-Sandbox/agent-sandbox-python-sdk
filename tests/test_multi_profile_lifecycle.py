"""Independent POP and Team-key service fixtures. These regressions run without cloud credentials."""

import asyncio
from copy import deepcopy
import inspect
import json
from pathlib import Path
import runpy
import sys
from threading import Lock
from types import SimpleNamespace

import httpx
import pytest

from alibabacloud_credentials.exceptions import CredentialException

from agent_sandbox_sdk import AgentSandbox, CloudApiError, CloudResponseContractError, PreviewUnsupportedError, TemplateOperationError, UNSET
from agent_sandbox_sdk import _preview_control
from agent_sandbox_sdk._control import validate_native_request


TEAM = "team-test"
AUTH = {"team_id": TEAM}
SIZE = {"cpu": 1, "memory_size": 2048}
CREATE = {**AUTH, "build_config": {"image": "registry/image"}, "runtime_config": SIZE}
DOMAIN = "cn-hangzhou.e2b.fc.aliyuncs.com"


def run(value):
    return asyncio.run(value) if inspect.isawaitable(value) else value


class Services:
    def __init__(self, asynchronous, monkeypatch):
        self.asynchronous = asynchronous
        self.lock = Lock()
        self.reads = []
        self.templates = {}
        self.instances = {}
        self.instance_templates = {}
        self.gateway_pages = 0
        self.writes = []
        self.launches = []
        self.errors = {}
        self.count = 0
        self.launch_override = {}
        self.launch_response = None
        transport = httpx.MockTransport(self.sandbox_http)
        monkeypatch.setattr(_preview_control, "httpx", SimpleNamespace(
            Request=httpx.Request, Client=lambda **kw: httpx.Client(transport=transport, **kw),
            AsyncClient=lambda **kw: httpx.AsyncClient(transport=transport, **kw)))

    def make_client(self):
        api = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com", api_key="fixture-key", api_key_team_id=TEAM,
                           credential=SimpleNamespace())

        async def request_async(*args, **kwargs):
            return self.pop(*args, **kwargs)

        api._transport.request = lambda *args, **kwargs: self.pop(*args, **kwargs)
        api._transport.request_async = request_async
        prefix = "Async" if self.asynchronous else ""
        return getattr(api, prefix + "Template"), getattr(api, prefix + "Sandbox")

    def pop(self, action, *, path, query, body, **unused):
        if action == "ListSandboxes":
            self.reads.append((action, deepcopy(query)))
            rows = []
            for sid, instance in self.instances.items():
                row = deepcopy(instance)
                row.pop("metadata", None)
                physical = self.instance_templates.get(sid, row.get("templateID"))
                if query.get("templateID") and physical != query["templateID"]:
                    continue
                name = row["templateID"] if sid in self.instance_templates else self.templates.get(physical, {}).get("name", "")
                rows.append(dict(row, teamID=TEAM, templateID=physical, templateName=name))
            if query.get("templateName"):
                rows = [v for v in rows if v["templateName"] == query["templateName"]]
            if query.get("resourceTags"):
                rows = [v for v in rows if all({"tagKey": tag["key"], "tagValue": tag["value"]}
                                                in v.get("resourceTags", ()) for tag in query["resourceTags"])]
            limit = query.get("maxResults", 20)
            page, token = self.page(rows, query.get("nextToken"), limit)
            return 200, {"x-acs-request-id": "sandbox-pop"}, {
                "sandboxes": page, "maxResults": limit, **({"nextToken": token} if token else {})}
        validate_native_request(action, path, query, body)
        key = path.get("templateID") or (body["name"] if action == "CreateTemplate" else "")
        if action in ("CreateTemplate", "UpdateTemplate", "DeleteTemplate"):
            self.writes.append((action, key))
        else:
            self.reads.append((action, key))
        error = self.errors.get((action, key))
        if error:
            if isinstance(error, Exception):
                raise error
            return error
        meta = {"x-acs-request-id": "req-fixture"}
        receipt = {"code": "200", "message": "success", "requestId": "req-fixture"}
        if action == "CreateTemplate":
            with self.lock:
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
            if prefix := query.get("prefix"):
                candidates = [row for row in candidates if row["name"].startswith(prefix)]
            for tag in query.get("resourceTags", ()):
                candidates = [r for r in candidates if any(
                    ("key" not in tag or tag["key"] == t["tagKey"]) and ("value" not in tag or tag["value"] == t["tagValue"])
                    for t in r.get("resourceTags", []))]
            rows, token = self.page(candidates, query.get("nextToken"), query.get("maxResults", 20))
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
        return 200, meta, {"requestId": "req-fixture", "success": True, "httpStatusCode": 200}

    @staticmethod
    def page(rows, token, limit):
        start = int(token or 0)
        end = start + limit
        return rows[start:end], str(end) if end < len(rows) else None

    def sandbox_http(self, req):
        assert req.headers["X-API-Key"] == "fixture-key"
        if req.url.path == "/v2/sandboxes":
            self.gateway_pages += 1
            rows, token = self.page(list(self.instances.values()), req.url.params.get("nextToken"),
                                    int(req.url.params.get("limit", "20")))
            return httpx.Response(200, json=rows, headers={"x-next-token": token} if token else {})
        if req.url.path == "/sandboxes":
            data = json.loads(req.content)
            assert "cpu" not in data and "memorySize" not in data
            if "templateName" in data:
                requested_name = data["templateName"]
                physical = next(
                    (tid for tid, row in self.templates.items()
                     if row.get("name") == requested_name and row.get("templateType", "default") != "layer"),
                    None,
                )
                if physical is None:
                    return httpx.Response(404, json={"code": "TemplateNotFound", "message": "template not found"})
            else:
                physical = data["templateID"]
            self.launches.append(physical)
            if self.launch_response is not None:
                return self.launch_response
            sid = f"s-{len(self.launches)}"
            rt = self.templates[physical]["runtimeConfig"]
            self.instance_templates[sid] = physical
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
    monkeypatch.delenv("AGENT_SANDBOX_TEMPLATE_PROFILES", raising=False)
    return Services(request.param, monkeypatch)


def items(page):
    result = []
    while page.has_next:
        result += run(page.next_items())
    return result


@pytest.mark.parametrize("value", ["profiles.json", " ", "null"])
def test_invalid_profile_env_precedes_cloud_requests(cloud, monkeypatch, value):
    monkeypatch.setenv("AGENT_SANDBOX_TEMPLATE_PROFILES", value)
    templates, _ = cloud.make_client()
    with pytest.raises(ValueError, match="AGENT_SANDBOX_TEMPLATE_PROFILES"):
        run(templates.create("invalid", **CREATE))
    assert not cloud.reads and not cloud.writes


def test_profile_name_and_tag_limits_are_decided_by_pop(cloud, monkeypatch):
    templates, _ = cloud.make_client()
    name = "_group.实验_" + "x" * 37 + "_1_2048_d"
    rows = [{"cpu": 2, "memory_size": mb} for mb in range(1024, 1042)]
    monkeypatch.setenv("AGENT_SANDBOX_TEMPLATE_PROFILES", json.dumps(rows))
    tags = [{"tag_key": f"k{i}", "tag_value": "v"} for i in range(19)]
    created = run(templates.create(name, resource_tags=tags, **CREATE)).template
    raw = cloud.templates[created.template_id]
    assert raw["name"] == f"abx_{name}_1_2048_d"
    sent = {t["tagKey"]: t["tagValue"] for t in raw["resourceTags"]}
    assert len(sent) == 21 and len(sent["abx-profile-sizes"]) > 128
    read = run(templates.get_info(created.profiles[-1].template_id, **AUTH)).template
    assert read.name == name and len(read.profiles) == 19 and len(read.resource_tags) == 19
    assert [item.name for item in items(templates.list(**AUTH))] == [name]
    cloud.errors["CreateTemplate", f"abx_{name}x_1_2048_d"] = (
        400, {"x-acs-request-id": "rejected"}, {"code": "InvalidName"})
    with pytest.raises(CloudApiError) as refusal:
        run(templates.create(name + "x", resource_tags=tags, **CREATE))
    assert (refusal.value.code, refusal.value.request_id) == ("InvalidName", "rejected")


def test_additional_sizes_reach_pop_and_select_the_returned_member_id(cloud, monkeypatch):
    sizes = [(-0.5, -1), (0, 0), (0.1, 512), (0.5, 1024)]
    rows = [{"cpu": cpu, "memory_size": memory} for cpu, memory in sizes]
    monkeypatch.setenv("AGENT_SANDBOX_TEMPLATE_PROFILES", json.dumps(rows))
    templates, _ = cloud.make_client()
    created = run(templates.create("sizes", **CREATE)).template
    assert [(p.cpu, p.memory_size) for p in created.profiles] == [(1, 2048), *sizes]
    assert len(cloud.templates) == len(sizes) + 1
    monkeypatch.delenv("AGENT_SANDBOX_TEMPLATE_PROFILES")
    templates, sandboxes = cloud.make_client()
    for p in created.profiles[1:]:
        sent = cloud.templates[p.template_id]
        assert (sent["runtimeConfig"]["cpu"], sent["runtimeConfig"]["memorySize"]) == (p.cpu, p.memory_size)
        tags = {tag["tagKey"]: tag["tagValue"] for tag in sent["resourceTags"]}
        assert tags["abx-profile-sizes"] == "1x2048.-0p5x-1.0x0.0p1x512.0p5x1024"
        assert run(templates.get_info(p.template_id, **AUTH)).template.template_id == created.template_id
        run(sandboxes.create(created.template_id, cpu=p.cpu, memory_size=p.memory_size, **AUTH))
        assert cloud.launches[-1] == p.template_id


def test_empty_profile_array_creates_only_the_requested_default(cloud, monkeypatch):
    monkeypatch.setenv("AGENT_SANDBOX_TEMPLATE_PROFILES", "[]")
    templates, sandboxes = cloud.make_client()
    created = run(templates.create("single", **CREATE)).template
    assert [(p.cpu, p.memory_size, p.template_id) for p in created.profiles] == [(1, 2048, created.template_id)]
    assert cloud.writes == [("CreateTemplate", "abx_single_1_2048_d")]
    assert [t.template_id for t in items(templates.list(**AUTH))] == [created.template_id]
    monkeypatch.setenv("AGENT_SANDBOX_TEMPLATE_PROFILES", '[{"cpu":4,"memory_size":8192}]')
    cloud.errors["ListTemplates", ""] = (403, {}, {"code": "Forbidden"})
    cloud.reads.clear()
    assert run(templates.get_info(created.template_id, **AUTH)).template.name == "single"
    sb = run(sandboxes.create(created.template_id, cpu=1, memory_size=2048, **AUTH))
    assert sb.result.sandbox.template_id == created.template_id
    assert [item.sandbox_id for item in items(sandboxes.list(template_id=created.template_id, **AUTH))] == [sb.sandbox_id]
    run(templates.update(created.template_id, runtime_config={"disk_size": 3072}, **AUTH))
    run(templates.delete(created.template_id, **AUTH))
    assert all(action in ("GetTemplate", "ListSandboxes") for action, _ in cloud.reads)
    assert sum(action == "ListSandboxes" for action, _ in cloud.reads) == 1
    assert not cloud.templates


def test_launch_needs_only_the_default_and_selected_ids(cloud):
    templates, sandboxes = cloud.make_client()
    created = run(templates.create("visible", **CREATE)).template
    default, _, target, other = created.profiles
    del cloud.templates[other.template_id]
    sb = run(sandboxes.create(default.template_id, cpu=4, memory_size=8192, **AUTH))
    assert cloud.launches == [target.template_id]
    assert sb.result.sandbox.template_id == default.template_id
    cloud.templates["duplicate"] = {**cloud.templates[target.template_id], "templateID": "duplicate"}
    with pytest.raises(ValueError, match="multiple physical IDs"):
        run(sandboxes.create(default.template_id, cpu=4, memory_size=8192, **AUTH))
    del cloud.templates["duplicate"]
    sibling = created.profiles[1].template_id
    cloud.templates[sibling]["templateID"] = target.template_id
    with pytest.raises(ValueError, match="one physical template ID"):
        run(sandboxes.create(default.template_id, cpu=4, memory_size=8192, **AUTH))
    cloud.templates[sibling]["templateID"] = sibling
    with pytest.raises(TemplateOperationError):
        items(sandboxes.list(template_id=default.template_id, **AUTH))
    with pytest.raises(TemplateOperationError):
        run(sandboxes.create(default.template_id, cpu=8, memory_size=16384, **AUTH))
    del cloud.templates[default.template_id]
    with pytest.raises(TemplateOperationError):
        run(sandboxes.create(target.template_id, cpu=4, memory_size=8192, **AUTH))
    assert cloud.launches == [target.template_id]


def test_existing_name_is_unchanged_after_reconfiguring_sizes(cloud, monkeypatch):
    templates, _ = cloud.make_client()
    monkeypatch.setenv("AGENT_SANDBOX_TEMPLATE_PROFILES", '[{"cpu":2,"memory_size":4096}]')
    before = run(templates.create("demo", **CREATE)).template
    monkeypatch.setenv("AGENT_SANDBOX_TEMPLATE_PROFILES", '[{"cpu":3,"memory_size":6144}]')
    new = {**CREATE, "runtime_config": {"cpu": 2, "memory_size": 4096}}
    cloud.writes.clear()
    with pytest.raises(ValueError, match="already in use"):
        run(templates.create("demo", **new))
    assert not cloud.writes
    assert {p.template_id for p in before.profiles} == set(cloud.templates)
    run(templates.delete(before.template_id, **AUTH))
    after = run(templates.create("demo", **new)).template
    assert [(p.cpu, p.memory_size) for p in after.profiles] == [(2, 4096), (3, 6144)]
    assert after.template_id != before.template_id


def test_template_list_preserves_drifted_physical_rows(cloud):
    templates, _ = cloud.make_client()
    tags = [{"tag_key": "business", "tag_value": "reports"}]
    created = run(templates.create("reports", resource_tags=tags, **CREATE)).template
    drifted = created.profiles[-1].template_id
    row = cloud.templates[drifted]
    row["runtimeConfig"]["cpu"] = 16
    assert [(item.template_id, item.name) for item in items(templates.list(**AUTH))] == [
        (created.template_id, "reports"), (drifted, row["name"])]
    del row["runtimeConfig"]["cpu"]
    for query in ({"prefix": "abx_reports_"}, {"resource_tags": tags}):
        (item,) = items(templates.list(**query, **AUTH))
        assert (item.template_id, item.name) == (drifted, row["name"])
        assert len(item.resource_tags) == len(row["resourceTags"])
    row["templateType"] = "system"
    (item,) = items(templates.list(resource_tags=tags, **AUTH))
    assert (item.template_id, item.template_type) == (drifted, "system")
    row["teamID"] = "wrong"
    with pytest.raises(CloudResponseContractError):
        items(templates.list(**AUTH))


def test_unselected_size_drift_does_not_block_an_instance(cloud):
    templates, sandboxes = cloud.make_client()
    created = run(templates.create("reports", **CREATE)).template
    default, _, selected, drifted = created.profiles
    cloud.templates[drifted.template_id]["runtimeConfig"]["cpu"] = 16
    for selector in ({"template_id": default.template_id}, {"template_name": "reports"}):
        run(sandboxes.create(**selector, cpu=4, memory_size=8192, **AUTH))
    with pytest.raises(CloudResponseContractError) as failure:
        run(sandboxes.create(drifted.template_id, cpu=4, memory_size=8192, **AUTH))
    with pytest.raises(CloudResponseContractError) as failure:
        run(sandboxes.create(default.template_id, cpu=8, memory_size=16384, **AUTH))
    assert failure.value.request_id
    assert cloud.launches == [selected.template_id, selected.template_id]
    before = list(cloud.writes)
    with pytest.raises(CloudResponseContractError):
        run(templates.delete(default.template_id, **AUTH))
    assert cloud.writes == before


@pytest.mark.parametrize("cpu,memory", [(0.5, 2048), (0.1, 2048), (0.50000001, 2048), (0, 0), (-1, -1)])
def test_single_template_launch_matches_the_actual_size(cloud, monkeypatch, cpu, memory):
    monkeypatch.setenv("AGENT_SANDBOX_TEMPLATE_PROFILES", "[]")
    templates, sb = cloud.make_client()
    size = {"cpu": cpu, "memory_size": memory}
    created = run(templates.create("fixed", runtime_config=size, **AUTH))
    physical = created.template.template_id
    assert cloud.writes == [("CreateTemplate", "fixed")] and not cloud.reads
    assert run(sb.create(physical, **size, **AUTH)).sandbox_id
    assert cloud.reads == [("GetTemplate", physical)]
    with pytest.raises(ValueError, match="no matching"):
        run(sb.create(physical, cpu=cpu + 0.00000001, memory_size=memory, **AUTH))
    assert cloud.launches == [physical]


def test_invalid_size_selector_precedes_any_cloud_request(cloud):
    _, sandbox = cloud.make_client()
    for source in ({"template_id": "fixed"}, {"template_name": "by-name"}, {"snapshot_name": "team/snap"}):
        for half in ({"cpu": 2}, {"memory_size": 4096}):
            with pytest.raises(ValueError, match="cpu and memory_size must be supplied together"):
                run(sandbox.create(**AUTH, **source, **half))
    with pytest.raises(ValueError, match="snapshots preserve their original size"):
        run(sandbox.create(snapshot_name="team/snap", cpu=2, memory_size=4096, **AUTH))
    with pytest.raises(TypeError, match="memory_size"):
        run(sandbox.create("fixed", cpu=2, memory_size=None, **AUTH))
    assert not cloud.reads and not cloud.writes and not cloud.launches


def test_profile_env_only_needed_when_creating_template(cloud, monkeypatch):
    templates, _ = cloud.make_client()
    with monkeypatch.context() as config:
        config.setenv("AGENT_SANDBOX_TEMPLATE_PROFILES", '[{"cpu":4,"memory_size":12288},{"cpu":1,"memory_size":2048}]')
        created = run(templates.create("custom", **CREATE)).template
    assert [(p.cpu, p.memory_size) for p in created.profiles] == [(1, 2048), (4, 12288)]
    assert cloud.writes == [("CreateTemplate", "abx_custom_1_2048_d"), ("CreateTemplate", "abx_custom_4_12288")]

    templates, sandboxes = cloud.make_client()
    info = run(templates.get_info(created.template_id, **AUTH)).template
    custom = next(p for p in info.profiles if (p.cpu, p.memory_size) == (4, 12288))
    cloud.reads.clear()
    sb = run(sandboxes.create(created.template_id, cpu=4, memory_size=12288, **AUTH))
    assert cloud.reads[0] == ("GetTemplate", created.template_id)
    assert cloud.launches == [custom.template_id]
    assert sb.result.sandbox.template_id == created.template_id
    run(templates.delete(custom.template_id, **AUTH))
    assert not cloud.templates


def test_profile_retry_only_for_temporary_reads(cloud, monkeypatch):
    import ssl
    from agent_sandbox_sdk import _profile_operations
    delays = []
    async def async_sleep(delay):
        delays.append(delay)
    monkeypatch.setattr(_profile_operations.time, "sleep", delays.append)
    monkeypatch.setattr(_profile_operations.asyncio, "sleep", async_sleep)
    tpl, _ = cloud.make_client()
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


@pytest.mark.parametrize("omitted,start", [("t-3", "t-1"), ("t-1", "t-3")])
def test_delete_rechecks_missing_tagged_member_in_the_full_team_list(cloud, omitted, start):
    transport = cloud.pop
    tpl, _ = cloud.make_client()
    run(tpl.create("late", **CREATE))
    def tag_index_lags(action, **kwargs):
        status, headers, row = transport(action, **kwargs)
        if action == "ListTemplates" and kwargs["query"].get("resourceTags"):
            row["templates"] = [t for t in row["templates"] if t["templateID"] != omitted]
        return status, headers, row
    cloud.pop = tag_index_lags
    fresh, _ = cloud.make_client()
    run(fresh.delete(start, **AUTH))
    assert not cloud.templates
    deleted = [pid for action, pid in cloud.writes if action == "DeleteTemplate"]
    assert set(deleted) == {"t-1", "t-2", "t-3", "t-4"} and deleted[-1] == "t-1"


def test_native_sandbox_filter_consumes_one_service_page_per_call(cloud):
    tpl, sb = cloud.make_client()
    run(tpl.create("pages", **CREATE))
    cloud.instances["other"] = {"sandboxID": "other", "templateID": "base", "state": "running"}
    sid = run(sb.create("t-3", **AUTH)).sandbox_id
    pages = sb.list(template_id="t-1", max_results=1, **AUTH)
    assert run(pages.next_items()) == []
    assert pages.has_next and pages.next_token == "1"
    assert pages.last_metadata.request_id == "sandbox-pop" and not cloud.gateway_pages
    assert sum(action == "ListSandboxes" for action, _ in cloud.reads) == 1
    selected, = run(pages.next_items())
    assert (selected.sandbox_id, selected.template_id, selected.template_name) == (sid, "t-1", "pages")
    assert selected.extra_fields["templateID"] == "t-3"
    assert selected.extra_fields["templateName"] == cloud.templates["t-3"]["name"]
    assert not pages.has_next and not pages.next_token and not cloud.gateway_pages


def test_named_sandbox_list_keeps_empty_pop_page_for_incomplete_size_tags(cloud):
    _, sb = cloud.make_client()
    cloud.templates["t-1"] = {
        "teamID": TEAM, "templateID": "t-1", "name": "abx_reports_1_2048_d",
        "resourceTags": [{"tagKey": "abx-profile-set", "tagValue": "a" * 32}],
        "runtimeConfig": {"cpu": 1, "memorySize": 2048},
    }
    pages = sb.list(template_name="reports", **AUTH)
    assert run(pages.next_items()) == [] and not pages.has_next
    assert pages.last_metadata.request_id == "sandbox-pop"
    assert [action for action, _ in cloud.reads] == ["ListSandboxes", "ListTemplates"]
    with pytest.raises(CloudResponseContractError):
        run(sb.create(template_name="reports", **SIZE, **AUTH))
    assert not cloud.launches


def test_named_selection_ignores_unmarked_lookalikes_unless_named_exactly(cloud):
    _, sb = cloud.make_client()
    other = "abx_reports_1_2048_d"
    cloud.templates["fixed"] = {"templateID": "fixed", "teamID": TEAM, "name": "reports",
                                "runtimeConfig": {"cpu": 1, "memorySize": 2048}}
    cloud.templates["other"] = {"templateID": "other", "teamID": TEAM, "name": other}
    cloud.errors["GetTemplate", "other"] = (403, {"x-acs-request-id": "denied"}, {"code": "Forbidden"})
    run(sb.create(template_name="reports", **SIZE, **AUTH))
    assert not any(action == "GetTemplate" for action, _ in cloud.reads)
    with pytest.raises(CloudApiError) as refusal:
        run(sb.create(template_name=other, **SIZE, **AUTH))
    assert (refusal.value.status_code, refusal.value.request_id) == (403, "denied")
    assert cloud.launches == ["fixed"]


def test_named_selection_reads_missing_size_only_for_the_matching_template(cloud):
    tpl, sb = cloud.make_client()
    template = run(tpl.create("reports", **CREATE)).template
    default, selected = template.template_id, template.profiles[1].template_id
    listed = [{k: v for k, v in row.items() if k != "runtimeConfig"} for row in cloud.templates.values()]
    original = cloud.pop

    def sparse(action, **kwargs):
        if action == "ListTemplates":
            prefix = kwargs["query"].get("prefix", "")
            return 200, {}, {"templates": [row for row in listed if row["name"].startswith(prefix)]}
        return original(action, **kwargs)

    cloud.pop = sparse
    options = dict(template_name="reports", cpu=2, memory_size=4096, **AUTH)
    result = run(sb.create(**options))
    assert result.result.sandbox.template_id == default
    assert [key for action, key in cloud.reads if action == "GetTemplate"] == [default, selected]
    cloud.errors["GetTemplate", selected] = (403, {"x-acs-request-id": "denied-size"}, {"code": "Forbidden"})
    with pytest.raises(CloudApiError) as refusal:
        run(sb.create(**options))
    assert (refusal.value.status_code, refusal.value.request_id) == (403, "denied-size")
    cloud.templates[default]["name"] = "another"
    with pytest.raises(CloudResponseContractError, match="name"):
        run(sb.create(**options))
    assert cloud.launches == [selected]


def test_name_lookup_skips_other_templates_with_damaged_metadata(cloud):
    tpl, sb = cloud.make_client()
    run(tpl.create("other", **CREATE))
    run(tpl.create("wanted", **CREATE))
    cloud.templates["t-1"]["resourceTags"][0]["tagValue"] = "bad"
    original = cloud.pop
    prefixes = []
    def record(action, **kwargs):
        if action == "ListTemplates" and not kwargs["query"].get("resourceTags"):
            prefixes.append(kwargs["query"]["prefix"])
        return original(action, **kwargs)
    cloud.pop = record
    selected = run(sb.create(template_name="wanted", cpu=4, memory_size=8192, **AUTH))
    assert prefixes[:2] == ["wanted", "abx_wanted_"]
    assert selected.result.sandbox.template_name == "wanted"
    assert cloud.templates[cloud.launches[0]]["name"] == "abx_wanted_4_8192"


def test_keyed_name_with_ram_preserves_the_managed_default_selection(cloud):
    template, sandbox = cloud.make_client()
    default = run(template.create("reports", **CREATE)).template
    call = {"template_name": "reports", "idempotency_key": "fixture-key", **AUTH}

    created = run(sandbox.create(**call))
    assert created.result.sandbox.template_id == default.template_id
    assert created.result.sandbox.template_name == "reports"

    cloud.errors["ListTemplates", ""] = (403, {}, {"code": "Forbidden"})
    with pytest.raises(CloudApiError) as raised:
        run(sandbox.create(**call))
    assert raised.value.status_code == 403
    assert cloud.launches == [default.template_id]


def test_create_list_get_select_update_delete(cloud):
    tpl, _ = cloud.make_client()
    tags = [{"tag_key": "owner", "tag_value": "qa"}]
    default = run(tpl.create("reports", resource_tags=tags, **CREATE)).template
    assert [(p.cpu, p.memory_size, p.cloud_name) for p in default.profiles] == [
        (1, 2048, "abx_reports_1_2048_d"), (2, 4096, "abx_reports_2_4096"),
        (4, 8192, "abx_reports_4_8192"), (8, 16384, "abx_reports_8_16384")]
    assert default.template_id == default.profiles[0].template_id
    assert {p.template_id for p in default.profiles} == set(cloud.templates)
    assert all(p.status is UNSET for p in default.profiles)
    assert [action for action, _ in cloud.reads] == ["ListTemplates"]
    reader, sb = cloud.make_client()
    info = run(reader.get_info(default.template_id, **AUTH)).template
    assert (default.name, info.name, info.template_id) == ("reports", "reports", default.template_id)
    assert [(p.cpu, p.memory_size, p.status.state) for p in info.profiles] == [
        (1, 2048, "ready"), (2, 4096, "ready"), (4, 8192, "ready"), (8, 16384, "ready")]
    assert [(t.tag_key, t.tag_value) for t in info.resource_tags] == [("owner", "qa")]
    small, second, chosen, large = info.profiles
    assert [s.name for s in items(reader.list(**AUTH, max_results=1, resource_tags=tags))] == ["reports"]
    cloud.templates[second.template_id]["resourceTags"].pop(0)
    assert items(reader.list(**AUTH, resource_tags=tags)) == []
    cloud.templates[large.template_id]["status"] = {"state": "error", "reason": {"message": "bad build"}}
    detail = run(reader.get_info(chosen.template_id, **AUTH)).template
    assert detail.template_id == small.template_id
    assert detail.profiles[-1].status.reason.message == "bad build"
    other = run(sb.create(template_name="reports", cpu=4, memory_size=8192, metadata={"user": "yes", "abx:profile-name": "user label"}, **AUTH))
    preferred = run(sb.create(chosen.template_id, cpu=1, memory_size=2048, **AUTH))
    assert cloud.launches == [chosen.template_id, small.template_id]
    assert other.result.sandbox.template_id == preferred.result.sandbox.template_id == small.template_id
    assert other.result.sandbox.metadata == {"user": "yes", "abx:profile-name": "user label"}
    assert cloud.instances[other.sandbox_id]["metadata"] == other.result.sandbox.metadata
    assert not cloud.instances[preferred.sandbox_id]["metadata"]
    cloud.reads.clear()
    assert run(sb.connect(other.sandbox_id, **AUTH)).result.sandbox.template_id == chosen.cloud_name
    found = run(sb.get_info(other.sandbox_id, **AUTH))
    assert found.template_id == chosen.cloud_name and found.metadata == other.result.sandbox.metadata
    assert len(items(sb.list(**AUTH))) == 2
    assert not cloud.reads
    assert {s.sandbox_id for s in items(sb.list(template_id=chosen.template_id, **AUTH))} == {
        other.sandbox_id, preferred.sandbox_id}
    with pytest.raises(ValueError, match="keeps the CPU"):
        run(reader.update(large.template_id, runtime_config={"memory_size": 8192}, **AUTH))
    run(reader.update(chosen.template_id, runtime_config={"disk_size": 7168}, **AUTH))
    assert all(row["runtimeConfig"]["diskSize"] == 7168 for row in cloud.templates.values())
    deleted = run(reader.delete(chosen.template_id, **AUTH))
    assert deleted.code is None and deleted.request_id == "req-fixture"
    assert deleted.extra_fields == {"success": True, "httpStatusCode": 200}
    assert len(deleted.api_metadata.template_writes) == len(default.profiles)
    assert not cloud.templates
    assert [pid for action, pid in cloud.writes if action == "DeleteTemplate"] == [
        second.template_id, chosen.template_id, large.template_id, small.template_id]


def test_default_id_is_the_requested_size_not_the_smallest(cloud, monkeypatch):
    monkeypatch.setenv("AGENT_SANDBOX_TEMPLATE_PROFILES", json.dumps([
        {"cpu": 2, "memory_size": 4096}, {"cpu": 4, "memory_size": 8192}]))
    tpl, _ = cloud.make_client()
    created = run(tpl.create("large-default", build_config={"image": "registry/image"},
                             runtime_config={"cpu": 8, "memory_size": 16384}, **AUTH)).template
    assert [(p.cpu, p.memory_size) for p in created.profiles] == [(8, 16384), (2, 4096), (4, 8192)]
    assert created.template_id == created.profiles[0].template_id
    smaller = created.profiles[1]
    cloud.templates[smaller.template_id]["status"] = {"state": "error", "reason": {"message": "bad build"}}
    info = run(tpl.get_info(smaller.template_id, **AUTH)).template
    assert info.template_id == created.template_id
    assert info.profiles[0].cpu == 8
    assert info.profiles[1].status.state == "error"


def test_template_list_returns_one_grouped_service_page(cloud):
    tpl, _ = cloud.make_client()
    run(tpl.create("reports", **CREATE))
    run(tpl.create("fixed", build_config={"image": "base"}, **AUTH))
    pages = tpl.list(max_results=3, **AUTH)
    first = run(pages.next_items())
    assert [item.name for item in first] == ["reports"]
    assert pages.has_next and pages.next_token == "3"
    second = run(pages.next_items())
    assert [item.name for item in second] == ["fixed"]
    assert not pages.has_next


def test_template_prefix_matches_public_names_across_physical_pages(cloud, monkeypatch):
    monkeypatch.setenv("AGENT_SANDBOX_TEMPLATE_PROFILES", '[{"cpu":2,"memory_size":4096}]')
    templates, _ = cloud.make_client()
    tag = [{"tag_key": "owner", "tag_value": "qa"}]
    for name in ("abx_Report", "Other"):
        run(templates.create(name, resource_tags=tag, **CREATE))
    for name, tags in (("abx_Read", tag), ("abx_Read2", tag), ("abx_report", tag), ("abx_RePrivate", [])):
        run(templates.create(name, resource_tags=tags, build_config={"image": "base"}, **AUTH))

    query = dict(AUTH, prefix="abx_Re", max_results=1, resource_tags=tag)
    page = templates.list(**query)
    assert [row.name for row in run(page.next_items())] == ["abx_Read"]
    # A fresh client can resume with the public cursor.
    fresh, _ = cloud.make_client()
    resumed = fresh.list(next_token=page.next_token, **query)
    assert [row.name for row in items(resumed)] == ["abx_Read2", "abx_Report"]
    names = [row.name for row in items(templates.list(**AUTH))]
    assert [row.name for row in items(templates.list(prefix="", **AUTH))] == names
    assert "Other" in names and "abx_report" in names
    # Both native prefixes cover this group's physical names.
    assert sorted(row.name for row in items(templates.list(prefix="abx_", **AUTH))) == sorted(
        name for name in names if name.startswith("abx_"))
    assert not items(templates.list(prefix="Other_1", **AUTH))


@pytest.mark.parametrize("error, default_state", [
    ((403, {"x-acs-request-id": "auth"}, {"code": "NoPermission", "message": "denied"}), "failed"),
    ((200, {"x-acs-request-id": "invalid"}, {"code": "InvalidSize", "message": "invalid size"}), "unknown"),
    (httpx.ReadTimeout("unconfirmed"), "unknown"),
])
def test_first_create_stops_the_batch(cloud, error, default_state):
    tpl, _ = cloud.make_client()
    name = "abx_reports_1_2048_d"
    cloud.errors["CreateTemplate", name] = error
    if default_state == "failed":
        with pytest.raises(CloudApiError) as failure:
            run(tpl.create("reports", **CREATE))
        assert (failure.value.code, failure.value.message, failure.value.request_id) == ("NoPermission", "denied", "auth")
    else:
        with pytest.raises(TemplateOperationError) as failure:
            run(tpl.create("reports", **CREATE))
        partial = failure.value
        assert partial.template_id is None
        assert partial.creation_marker and partial.missing_sizes == ((1, 2048),)
        if isinstance(error, tuple):
            assert isinstance(partial.__cause__, CloudApiError)
            assert (partial.__cause__.code, partial.__cause__.request_id) == ("InvalidSize", "invalid")
        else:
            assert isinstance(partial.__cause__, httpx.ReadTimeout)
    assert cloud.writes == [("CreateTemplate", name)]


def test_template_profiles_example_reports_a_partial_create(monkeypatch, capsys):
    cloud = Services(False, monkeypatch)
    templates, sandbox = cloud.make_client()
    pop = cloud.pop

    def lose_additional_receipt(action, **options):
        if action == "CreateTemplate" and not options["body"]["name"].endswith("_d"):
            raise httpx.ReadTimeout("additional create result unknown")
        return pop(action, **options)

    cloud.pop = lose_additional_receipt
    example = Path(__file__).resolve().parents[1] / "examples" / "template_profiles.py"
    monkeypatch.syspath_prepend(str(example.parent))
    monkeypatch.setattr("_config.client_for_team", lambda _: SimpleNamespace(Template=templates, Sandbox=sandbox))
    monkeypatch.setattr(sys, "argv", [str(example), "--image", "fixture-image"])
    monkeypatch.setenv("SANDBOX_TEAM_ID", TEAM)
    monkeypatch.setenv("AGENT_SANDBOX_TEMPLATE_PROFILES", '[{"cpu":4,"memory_size":8192}]')
    with pytest.raises(SystemExit) as stopped:
        runpy.run_path(str(example), run_name="__main__")
    assert stopped.value.code == 1
    output = capsys.readouterr()
    assert len(output.err.splitlines()) == 1 and "default template ID: t-1" in output.err
    assert set(cloud.templates) == {"t-1"} and not cloud.launches


@pytest.mark.parametrize("failure_kind", ["rejected", "unknown", "cleanup_failed"])
def test_cleanup_only_owns_confirmed_creates(cloud, failure_kind):
    tpl, _ = cloud.make_client()
    cloud.errors["CreateTemplate", "abx_reports_4_8192"] = (
        httpx.ReadTimeout("lost") if failure_kind == "unknown" else
        (409, {"x-acs-request-id": "request"}, {"code": "AlreadyExists", "message": "in use"}))
    if failure_kind == "cleanup_failed":
        cloud.errors["DeleteTemplate", "t-1"] = (403, {"x-acs-request-id": "cleanup"}, {"code": "Forbidden"})
    with pytest.raises(TemplateOperationError) as failure:
        run(tpl.create("reports", **CREATE))
    assert failure.value.template_id == "t-1"
    deleted = [key for action, key in cloud.writes if action == "DeleteTemplate"]
    if failure_kind == "rejected":
        assert not cloud.templates and deleted[-1] == "t-1"
    else:
        assert "t-1" in cloud.templates
        if failure_kind == "cleanup_failed":
            assert "t-1" in deleted
        else:
            assert "t-1" not in deleted
    assert len(deleted) == len(set(deleted))


def test_unknown_create_and_rejected_cleanup_retain_only_recovery_details(cloud):
    tpl, _ = cloud.make_client()
    original = cloud.pop

    def faulty(action, **options):
        if action == "DeleteTemplate":
            physical = options["path"]["templateID"]
            if cloud.templates[physical]["name"] == "abx_reports_4_8192":
                return 403, {}, {"code": "Forbidden", "message": "private service detail", "requestId": "clean-403"}
        status, headers, result = original(action, **options)
        if action == "CreateTemplate" and options["body"]["name"] == "abx_reports_2_4096":
            return status, headers, {"code": "200", "requestId": "accepted-no-id"}
        return status, headers, result

    cloud.pop = faulty
    with pytest.raises(TemplateOperationError) as failure:
        run(tpl.create("reports", **CREATE))
    error = failure.value
    retained = {row["name"]: key for key, row in cloud.templates.items()}
    default, cleanup = retained["abx_reports_1_2048_d"], retained["abx_reports_4_8192"]
    marker = next(t["tagValue"] for t in cloud.templates[default]["resourceTags"] if t["tagKey"] == "abx-profile-set")
    assert len(retained) == 3 and error.creation_marker == marker
    assert error.template_id == default and error.failed_template_id == cleanup
    assert error.remaining_template_ids == (default, cleanup) and error.missing_sizes == ((2, 4096),)
    assert error.__cause__ is error.causes[0] and error.causes[1].status_code == 403
    assert error.request_ids == ("req-fixture", "accepted-no-id", "clean-403")
    assert {r.action for r in error.template_writes} == {"CreateTemplate", "DeleteTemplate"}
    assert "missing_sizes" in str(error) and "template_writes" in str(error)


@pytest.mark.parametrize("method,index", [
    ("update", 1),
    ("delete", 2),
])
def test_member_error_stops_following_writes(cloud, method, index):
    tpl, _ = cloud.make_client()
    default = run(tpl.create("series", **CREATE)).template.template_id
    profiles = run(tpl.get_info(default, **AUTH)).template.profiles
    bad = profiles[index].template_id
    cloud.errors[method.title() + "Template", bad] = (409, {"x-acs-request-id": "busy"}, {"code": "InUse"})
    args = {"runtime_config": {"disk_size": 7168}} if method == "update" else {}
    with pytest.raises(TemplateOperationError) as failure:
        run(getattr(tpl, method)(default, **args, **AUTH))
    assert failure.value.template_id == default
    assert failure.value.failed_template_id == bad and failure.value.request_ids == ("req-fixture", "busy")
    assert failure.value.template_writes[-1].template_id == bad
    assert failure.value.template_writes[-1].status_code == 409
    assert isinstance(failure.value.__cause__, CloudApiError) and failure.value.__cause__.request_id == "busy"
    assert default in cloud.templates
    if method == "update":
        assert "diskSize" not in cloud.templates[bad]["runtimeConfig"]
        assert cloud.templates[default]["runtimeConfig"]["diskSize"] == 7168
    else:
        assert profiles[1].template_id not in cloud.templates
        assert set(failure.value.remaining_template_ids) == set(cloud.templates)
        with pytest.raises(TemplateOperationError) as incomplete:
            run(tpl.get_info(default, **AUTH))
        assert set(incomplete.value.remaining_template_ids) == set(cloud.templates)
        assert incomplete.value.missing_sizes == ((profiles[1].cpu, profiles[1].memory_size),)
        cloud.errors.clear()
        with pytest.raises(TemplateOperationError) as second:
            run(tpl.delete(default, **AUTH))
        assert second.value.template_id == default
        assert set(cloud.templates) == {default}


def test_name_collision_missing_default_and_identity_conflict(cloud):
    tpl, sb = cloud.make_client()
    default = run(tpl.create("one", **CREATE)).template.template_id
    with pytest.raises(ValueError, match="already in use"):
        run(tpl.create("one", **CREATE))
    profiles = run(tpl.get_info(default, **AUTH)).template.profiles
    foreign = cloud.templates.pop(profiles[1].template_id)
    cloud.templates["replacement"] = {**foreign, "templateID": "replacement", "resourceTags": []}
    with pytest.raises(TemplateOperationError) as conflict:
        run(tpl.delete(default, **AUTH))
    assert conflict.value.template_id == default
    assert "replacement" in cloud.templates and default in cloud.templates
    with pytest.raises(TemplateOperationError) as incomplete:
        run(sb.create(default, cpu=2, memory_size=4096, **AUTH))
    assert incomplete.value.template_id == default
    del cloud.templates[default]
    with pytest.raises(TemplateOperationError) as missing:
        run(tpl.get_info(profiles[-1].template_id, **AUTH))
    assert missing.value.template_id is None
    assert [s.name for s in items(tpl.list(**AUTH))] == [foreign["name"]]


def test_fixed_template_matches_physical_id_and_retains_snapshots(cloud):
    tpl, sb = cloud.make_client()
    default = run(tpl.create("base", build_config={"image": "base"}, **AUTH)).template.template_id
    cloud.templates[default]["runtimeConfig"].update(cpu=2, memorySize=2048)
    cloud.reads.clear()
    with pytest.raises(ValueError, match="no matching"):
        run(sb.create(default, cpu=4.0, memory_size=8192, **AUTH))
    assert cloud.reads == [("GetTemplate", default)]
    with pytest.raises(ValueError, match="no matching"):
        run(sb.create(template_name="base", cpu=4, memory_size=8192, **AUTH))
    assert not cloud.launches
    actual = run(sb.create(template_name="base", cpu=2, memory_size=2048, **AUTH))
    cloud.instances["id-source"] = {"sandboxID": "id-source", "state": "running", "templateID": default}
    cloud.instances["from-snapshot"] = {"sandboxID": "from-snapshot", "state": "running",
                                        "templateID": default, "snapshotID": "8e0e7b03-465d-447a-85c5-03f3793bb306"}
    assert not cloud.instances[actual.sandbox_id]["metadata"]
    rows = items(sb.list(template_id=default, metadata={}, **AUTH))
    assert [s.sandbox_id for s in rows] == [actual.sandbox_id, "id-source", "from-snapshot"]
    assert rows[-1].snapshot_id == cloud.instances["from-snapshot"]["snapshotID"]
    assert cloud.reads[-1][1]["templateID"] == default and not cloud.gateway_pages


@pytest.mark.parametrize("filters", [
    {"template_id": "t-1"},
    {"template_name": "reports"},
    {"resource_tags": [{"tag_key": "owner", "tag_value": "qa"}]},
])
def test_unsupported_metadata_combinations_make_no_requests(cloud, filters):
    _, sb = cloud.make_client()
    with pytest.raises(PreviewUnsupportedError, match="metadata cannot be combined") as error:
        items(sb.list(metadata={"owner": "qa"}, **filters, **AUTH))
    assert error.value.operation_id == "ListSandboxes"
    assert not cloud.reads and not cloud.gateway_pages
    assert items(sb.list(metadata={"owner": "qa"}, resource_tags=[], **AUTH)) == []
    assert cloud.gateway_pages == 1 and not cloud.reads


def test_explicit_metadata_cannot_change_template_identity(cloud):
    template, sb = cloud.make_client()
    first = run(template.create("first", **CREATE)).template
    second = run(template.create("second", **CREATE)).template
    metadata = {"abx:profile-physical": second.template_id}
    sandbox = run(sb.create(first.template_id, **SIZE, metadata=metadata, **AUTH))
    assert cloud.instances[sandbox.sandbox_id]["metadata"] == {"abx:profile-physical": second.template_id}
    assert items(sb.list(template_id=second.template_id, **AUTH)) == []
    assert [item.sandbox_id for item in items(sb.list(template_id=first.template_id, **AUTH))] == [sandbox.sandbox_id]


def test_cloud_permission_failure_after_identifying_multi_size_never_falls_back(cloud):
    tpl, sb = cloud.make_client()
    default = run(tpl.create("protected", **CREATE)).template.template_id
    cloud.errors["ListTemplates", ""] = (403, {"x-acs-request-id": "restricted"}, {"code": "Forbidden"})
    cloud.reads.clear()
    direct = run(sb.create(default, **AUTH))
    assert direct.result.sandbox.template_id == cloud.templates[default]["name"] and cloud.reads == []
    selected = run(sb.create(default, cpu=1, memory_size=2048, **AUTH))
    assert selected.result.sandbox.template_id == default
    with pytest.raises(ValueError, match="no matching"):
        run(sb.create(default, cpu=3, memory_size=6144, **AUTH))
    assert cloud.reads == [("GetTemplate", default)] * 2
    with pytest.raises(CloudApiError) as refused:
        run(sb.create(default, cpu=2, memory_size=4096, **AUTH))
    assert refused.value.request_id == "restricted" and cloud.launches == [default, default]
    cloud.errors["GetTemplate", default] = (403, {}, {"code": "Forbidden"})
    assert run(sb.create(default, **AUTH)).sandbox_id
    with pytest.raises(CloudApiError):
        run(sb.create(default, cpu=2, memory_size=4096, **AUTH))
    assert cloud.launches == [default] * 3
    with pytest.raises(CloudApiError) as missing:
        run(sb.create("missing", cpu=2, memory_size=4096, **AUTH))
    assert (missing.value.status_code, missing.value.code) == (404, "TemplateNotFound")
    assert cloud.launches == [default] * 3


@pytest.mark.parametrize("selector", ["template_name", "template_id"])
@pytest.mark.parametrize("kind", ["default", "layer"])
def test_fixed_template_preserves_empty_launch_receipt_id(cloud, selector, kind):
    tpl, sb = cloud.make_client()
    physical = run(tpl.create("fixed", build_config={"image": "base"}, **AUTH)).template.template_id
    cloud.templates[physical]["templateType"] = kind
    cloud.templates[physical]["runtimeConfig"].update(cpu=2, memorySize=2048)
    cloud.launch_override["templateID"] = ""
    source = {selector: "fixed" if selector == "template_name" else physical}
    handle = run(sb.create(**source, cpu=2, memory_size=2048, **AUTH))
    assert handle.sandbox_id == "s-1" and handle.result.sandbox.template_id == ""
    assert cloud.launches == [physical]


@pytest.mark.parametrize("actual", ["other-cloud-template", ""])
def test_receipt_mismatch_keeps_created_instance_id(cloud, actual):
    tpl, sb = cloud.make_client()
    default = run(tpl.create("different", **CREATE)).template.template_id
    cloud.launch_override["templateID"] = actual
    from agent_sandbox_sdk import CloudResponseContractError
    with pytest.raises(CloudResponseContractError) as failure:
        run(sb.create(default, cpu=4, memory_size=8192, **AUTH))
    assert failure.value.sandbox_id == "s-1" and failure.value.template_id == cloud.launches[0]


def test_service_selector_without_a_pop_template_id(cloud):
    _, sandbox = cloud.make_client()
    selector = "service-selector"
    cloud.launch_response = httpx.Response(201, json={
        "sandboxID": "selected", "templateID": selector, "domain": DOMAIN,
        "envdVersion": "0.6.1", "envdAccessToken": "fixture-instance",
    })
    handle = run(sandbox.create(selector, **AUTH))
    assert handle.sandbox_id == "selected" and cloud.launches == [selector]

    cloud.launch_response = httpx.Response(400, headers={"x-request-id": "create-id"},
                                          json={"code": "Unavailable", "message": "cannot launch"})
    with pytest.raises(CloudApiError) as unconfigured:
        run(sandbox.create(selector, **AUTH))
    assert (unconfigured.value.status_code, unconfigured.value.code, unconfigured.value.request_id) == (
        400, "Unavailable", "create-id")
    with pytest.raises(CloudApiError) as sized:
        run(sandbox.create(selector, **SIZE, **AUTH))
    assert (sized.value.status_code, sized.value.code, sized.value.request_id) == (
        404, "TemplateNotFound", "req-fixture")
    assert cloud.reads == [("GetTemplate", selector)]
    assert cloud.launches == [selector, selector]


@pytest.mark.parametrize("reject_one", (False, True))
def test_parallel_creates_submit_every_additional_size(cloud, monkeypatch, reject_one):
    import threading
    cpus = range(2, 11)
    monkeypatch.setenv("AGENT_SANDBOX_TEMPLATE_PROFILES", json.dumps(
        [{"cpu": cpu, "memory_size": cpu * 2048} for cpu in cpus]))
    service = cloud.pop
    tpl, _ = cloud.make_client()
    arrived = set()
    record = threading.Lock()
    sync_gate = threading.Event()
    async_gate = asyncio.Event()

    def member(action, options):
        if action != "CreateTemplate" or options["body"]["name"].endswith("_d"):
            return None
        with record:
            name = options["body"]["name"]
            arrived.add(name)
            if len(arrived) == 2:
                sync_gate.set()
                if cloud.asynchronous:
                    async_gate.set()
            assert cloud.templates.get("t-1") is not None
        return name

    def sync_call(action, **options):
        if member(action, options):
            assert sync_gate.wait(timeout=3)
        return service(action, **options)

    async def async_call(action, **options):
        if member(action, options):
            await asyncio.wait_for(async_gate.wait(), timeout=3)
        return service(action, **options)

    tpl._client._transport.request = sync_call
    tpl._client._transport.request_async = async_call
    if reject_one:
        cloud.errors["CreateTemplate", "abx_bounded_4_8192"] = (409, {}, {"code": "Conflict"})
        with pytest.raises(TemplateOperationError):
            run(tpl.create("bounded", **CREATE))
    else:
        created = run(tpl.create("bounded", **CREATE)).template
        assert len(created.profiles) == 10
        assert {p.template_id for p in created.profiles} == set(cloud.templates)
    assert arrived == {f"abx_bounded_{cpu}_{cpu * 2048}" for cpu in cpus}
    assert len([call for call in cloud.writes if call[0] == "CreateTemplate"]) == 10


def test_explicit_deadline_stops_new_creates_and_retains_known_ids(cloud, monkeypatch):
    from agent_sandbox_sdk import _profile_operations
    tpl, _ = cloud.make_client()
    service = cloud.pop
    clock = [1000.0]

    def write(action, **kwargs):
        response = service(action, **kwargs)
        if action == "CreateTemplate":
            clock[0] += 2.0
        return response

    # Keep the event loop's real clock intact.
    monkeypatch.setattr(_profile_operations, "time", SimpleNamespace(monotonic=lambda: clock[0]))
    cloud.pop = write
    with pytest.raises(TemplateOperationError) as failure:
        run(tpl.create("cutoff", request_timeout=1, **CREATE))
    assert failure.value.template_id == "t-1"
    assert len(cloud.templates) == 1 and cloud.writes == [("CreateTemplate", "abx_cutoff_1_2048_d")]


def test_async_cancel_reports_acknowledged_default_without_cleanup(monkeypatch):
    cloud = Services(True, monkeypatch)
    tpl, _ = cloud.make_client()

    async def exercise():
        sent = asyncio.Event()
        blocked = asyncio.Event()
        original = tpl._client._transport.request_async
        async def paused_after_submission(action, **kwargs):
            if action == "CreateTemplate" and not kwargs["body"]["name"].endswith("_d"):
                sent.set()
                await blocked.wait()
            return await original(action, **kwargs)

        tpl._client._transport.request_async = paused_after_submission
        task = asyncio.create_task(tpl.create("cancelled", **CREATE))
        await asyncio.wait_for(sent.wait(), timeout=3)
        task.cancel()
        with pytest.raises(TemplateOperationError) as cancellation:
            await task
        assert isinstance(cancellation.value.__cause__, asyncio.CancelledError)
        assert cancellation.value.template_id == "t-1"
        assert cloud.writes == [("CreateTemplate", "abx_cancelled_1_2048_d")]

    asyncio.run(exercise())


def test_503_retries_only_failed_template_page(cloud, monkeypatch):
    from agent_sandbox_sdk import _profile_operations
    tpl, _ = cloud.make_client()
    run(tpl.create("reports", **CREATE))
    run(tpl.create("fixed", build_config={"image": "base"}, **AUTH))
    source = cloud.pop
    attempts = []
    async def skip_sleep(_delay):
        pass
    monkeypatch.setattr(_profile_operations.time, "sleep", lambda _delay: None)
    monkeypatch.setattr(_profile_operations.asyncio, "sleep", skip_sleep)

    def once(action, **kwargs):
        if action == "ListTemplates":
            token = kwargs["query"].get("nextToken")
            attempts.append(token)
            if token == "1" and attempts.count(token) == 1:
                return 503, {}, {"code": "Busy"}
        return source(action, **kwargs)
    cloud.pop = once
    assert [row.name for row in items(tpl.list(max_results=1, **AUTH))] == ["reports", "fixed"]
    assert attempts == [None, "1", "1", "2", "3", "4"]


def test_filter_requires_all_profile_ids_and_never_claims_a_recreated_name(cloud):
    tpl, sb = cloud.make_client()
    original = run(tpl.create("again", **CREATE)).template
    old_instance = run(sb.create(original.template_id, cpu=4, memory_size=8192, **AUTH))
    old_member = original.profiles[2]
    disappeared = cloud.templates.pop(old_member.template_id)
    with pytest.raises(TemplateOperationError) as missing:
        items(sb.list(template_id=original.template_id, **AUTH))
    assert missing.value.template_id == original.template_id

    cloud.templates[old_member.template_id] = disappeared
    run(tpl.delete(original.template_id, **AUTH))
    recreated = run(tpl.create("again", **CREATE)).template
    assert original.template_id != recreated.template_id
    # POP retains the old ID even when the name and caller metadata match the new template.
    assert cloud.instances[old_instance.sandbox_id]["templateID"] == old_member.cloud_name
    cloud.instances[old_instance.sandbox_id]["metadata"]["abx:profile-physical"] = recreated.profiles[2].template_id
    assert items(sb.list(template_id=recreated.template_id, **AUTH)) == []


def test_transport_credential_error_is_not_a_confirmed_template_rejection(cloud):
    templates, sandboxes = cloud.make_client()
    error = CredentialException("request result unavailable")
    cloud.errors["CreateTemplate", "abx_broken_4_8192"] = error
    with pytest.raises(TemplateOperationError) as partial:
        run(templates.create("broken", **CREATE))
    assert isinstance(partial.value.__cause__, CredentialException)
    default = partial.value.template_id
    assert default in cloud.templates

    cloud.errors["GetTemplate", default] = error
    with pytest.raises(CredentialException):
        run(sandboxes.create(default, cpu=1, memory_size=2048, **AUTH))
    assert not cloud.launches


def test_selected_template_build_failure_is_returned_by_create_sandbox(cloud):
    tpl, sb = cloud.make_client()
    template = run(tpl.create("build", **CREATE)).template
    cloud.templates[template.template_id]["status"] = {"state": "error", "reason": {"message": "image unavailable"}}
    cloud.launch_response = httpx.Response(409, json={"code": "TemplateNotReady", "message": "cloud build failed"},
                                           headers={"x-request-id": "sandbox-request"})
    with pytest.raises(CloudApiError) as failure:
        run(sb.create(template.template_id, **AUTH))
    assert (failure.value.code, failure.value.message, failure.value.request_id) == (
        "TemplateNotReady", "cloud build failed", "sandbox-request")
    assert cloud.launches == [template.template_id]


def test_invalid_shared_creation_fields_do_not_submit_an_operation(cloud):
    tpl, _ = cloud.make_client()
    for args, error in [
        ({"client_token": "retry"}, TypeError),
        ({"resource_tags": [{"tag_key": "abx-profile-set", "tag_value": "user"}]}, ValueError),
    ]:
        with pytest.raises(error):
            run(tpl.create("invalid", **args, **CREATE))
    assert not cloud.reads and not cloud.writes


@pytest.mark.parametrize("phase", ["ListTemplates", "CreateTemplate"])
def test_cancel_before_and_after_the_default_write(monkeypatch, phase):
    cloud = Services(True, monkeypatch)
    tpl, _ = cloud.make_client()

    async def exercise():
        sent = asyncio.Event()
        parked = asyncio.Event()
        original = tpl._client._transport.request_async

        async def blocked(action, **options):
            if action == phase:
                sent.set()
                await parked.wait()
            return await original(action, **options)

        tpl._client._transport.request_async = blocked
        task = asyncio.create_task(tpl.create("interrupted", **CREATE))
        await asyncio.wait_for(sent.wait(), timeout=3)
        task.cancel()
        if phase == "ListTemplates":
            with pytest.raises(asyncio.CancelledError):
                await task
        else:
            with pytest.raises(TemplateOperationError) as cancelled:
                await task
            assert isinstance(cancelled.value.__cause__, asyncio.CancelledError)
            assert cancelled.value.template_id is None
        assert not cloud.writes

    asyncio.run(exercise())



@pytest.mark.parametrize("kind,key", [(None, "abx-profile-set"), ("layer", "abx-profile-sizes")])
def test_single_template_preserves_user_tags_with_profile_key_names(cloud, kind, key):
    tpl, _ = cloud.make_client()
    options = {"template_type": kind} if kind else {}
    created = run(tpl.create("single", build_config={"image": "base"}, resource_tags=[{"tag_key": key, "tag_value": "x"}],
                             **options, **AUTH))
    item = run(tpl.get_info(created.template.template_id, **AUTH)).template
    assert item.name == "single" and item.profiles is UNSET
    assert [(t.tag_key, t.tag_value) for t in item.resource_tags] == [(key, "x")]


def test_template_name_listing_binds_current_family_across_empty_pages(cloud):
    tpl, sb = cloud.make_client()
    family = run(tpl.create("family", **CREATE)).template
    other = run(tpl.create("family-extra", build_config={"image": "base"}, **AUTH)).template.template_id
    cloud.instances.update({
        "other": {"sandboxID": "other", "state": "running", "templateID": other},
        "selected": {"sandboxID": "selected", "state": "running", "templateID": family.profiles[-1].template_id},
    })
    state = ["running"]
    pages = sb.list(template_name="family", state=state, max_results=1, **AUTH)
    state.clear()
    query = pages.query
    query["state"].append("paused")
    assert pages.query["state"] == ["running"] and pages.limit == 1
    assert run(pages.next_items()) == [] and pages.has_next
    resumed = sb.list(template_name="family", state=["running"], max_results=1, next_token=pages.next_token, **AUTH)
    # A second template with this name appears between the two requests.
    cloud.templates["duplicate"] = {"templateID": "duplicate", "teamID": TEAM, "name": "family", "status": {"state": "ready"}}
    assert [s.sandbox_id for s in run(pages.next_items())] == ["selected"]
    assert [s.sandbox_id for s in run(resumed.next_items())] == ["selected"]
    missing = sb.list(template_name="Family", **AUTH)
    assert run(missing.next_items()) == [] and missing.last_metadata.request_id == "sandbox-pop"
    cloud.reads.clear()
    with pytest.raises(ValueError, match="api_key_team_id"):
        run(sb.list(team_id="different", metadata={"app": "x"}).next_items())
    assert cloud.reads == []


def test_tagged_template_id_includes_other_sizes_and_preserves_pop_receipt(cloud):
    templates, sb = cloud.make_client()
    family = run(templates.create("sized", **CREATE)).template
    tag = {"tagKey": "app", "tagValue": "test"}
    cloud.instances["hit"] = {"sandboxID": "hit", "state": "running", "templateID": family.profiles[-1].template_id,
                              "resourceTags": [tag]}
    cloud.instances["miss"] = {"sandboxID": "miss", "state": "running", "templateID": family.template_id,
                               "resourceTags": []}
    pages = sb.list(team_id=TEAM, template_id=family.template_id, resource_tags=[{"tag_key": "app", "tag_value": "test"}])
    row, = run(pages.next_items())
    assert (row.sandbox_id, row.template_id, row.template_name) == ("hit", family.template_id, "sized")
    assert pages.last_metadata.request_id == "sandbox-pop"
    named = sb.list(team_id=TEAM, template_name="sized", resource_tags=[{"tag_key": "app", "tag_value": "test"}])
    assert [item.sandbox_id for item in run(named.next_items())] == ["hit"]
