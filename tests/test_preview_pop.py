"""Public calls against independent examples of current-service requests and responses."""

import asyncio
import inspect

import pytest

from agent_sandbox_sdk import AgentSandbox, CloudApiError, CloudResponseContractError, PreviewUnsupportedError, UNSET
from agent_sandbox_sdk._control import validate_native_request


class SignedCalls:
    def __init__(self, responses):
        self.calls = []
        self.responses = list(responses)

    def request(self, action, *, path, query, body, headers, request_timeout):
        validate_native_request(action, path, query, body)
        self.calls.append((action, path, query, body))
        return self.responses.pop(0)

    async def request_async(self, *args, **kwargs):
        return self.request(*args, **kwargs)


@pytest.fixture(params=[False, True], ids=["sync", "async"])
def session(request):
    def make(family, *responses):
        api = AgentSandbox(endpoint="http://localhost")
        transport = SignedCalls(responses)
        api._transport = transport
        return getattr(api, ("Async" if request.param else "") + family), transport
    return make


def run(value):
    return asyncio.run(value) if inspect.isawaitable(value) else value


def response(payload, status=200):
    return status, {"x-acs-request-id": "request"}, payload


def team_page(number, total, name):
    return response({"teams": [{"teamID": "t", "teamName": name, "plan": "pro"}], "total": total,
                     "pageSize": 1, "pageNumber": number})


def test_team_cursor_retains_filters_and_supports_explicit_resume(session):
    team, wire = session("Team", team_page(1, 2, "shared-name"), team_page(2, 2, "shared-name"))
    first = team.list(name="shared-name", max_results=1)
    row, = run(first.next_items())
    assert (row.name, row.team_id, row.qos) == ("shared-name", "t", UNSET)
    assert not hasattr(row, "team_name")
    assert first.last_result.max_results == 1
    assert first.last_result.next_token == first.next_token
    token = first.next_token
    with pytest.raises(PreviewUnsupportedError):
        run(team.list(name="changed", max_results=1, next_token=token).next_items())
    second = team.list(name="shared-name", max_results=1, next_token=token)
    assert run(second.next_items())[0].name == "shared-name"
    assert not second.has_next
    assert [c[2] for c in wire.calls] == [
        {"teamName": "shared-name", "pageSize": 1, "pageNumber": 1},
        {"teamName": "shared-name", "pageSize": 1, "pageNumber": 2},
    ]


def test_explicit_qos_is_never_sent_as_a_private_plan(session):
    team, wire = session("Team")
    with pytest.raises(PreviewUnsupportedError, match="qos"):
        run(team.create(name="new", qos="performance"))
    assert wire.calls == []


def test_foreign_key_never_reaches_caller_or_rotates(session):
    foreign = response({"apiKey": {"teamID": "other", "apiKeyID": "key", "apiKeyValue": "foreign-secret"}})
    keys, wire = session("ApiKey", foreign, foreign)
    for method in (keys.get_info, keys.reset):
        with pytest.raises(CloudResponseContractError) as caught:
            run(method("key", team_id="ours"))
        assert "foreign-secret" not in str(caught.value)
    assert [call[0] for call in wire.calls] == ["DescribeApiKey", "DescribeApiKey"]


@pytest.mark.parametrize("options, entity", [
    ({}, UNSET), ({"empty_body": True}, {}),
    ({"ip_whitelist": None, "allowed_vpcs": None}, {"ipWhitelist": None, "vpcBindings": None}),
    ({"ip_blacklist": [], "allowed_vpcs": []}, {"ipBlacklist": [], "vpcBindings": []}),
])
def test_api_key_updates_preserve_body_presence_and_scope(session, options, entity):
    checked = response({"apiKey": {"teamID": "ours", "apiKeyID": "key"}})
    edited = response({"apiKey": {"teamID": "ours", "apiKeyID": "key", "apiKeyName": "mine",
                                   "vpcBindings": ["vpc-one"]},
                       "ipWhitelist": [{"ipAddress": "192.0.2.1"}]})
    keys, wire = session("ApiKey", checked, edited)
    item = run(keys.update("key", team_id="ours", **options)).api_key
    assert (item.api_key_id, item.name, item.allowed_vpcs) == ("key", "mine", ["vpc-one"])
    assert item.ip_whitelist[0].ip_address == "192.0.2.1"
    assert wire.calls == [("DescribeApiKey", {"apiKeyID": "key"}, {}, UNSET),
                          ("UpdateApiKey", {"apiKeyID": "key"}, {}, entity)]


def test_api_key_list_rejects_wrong_team(session):
    page = response({"apiKeys": [{"teamID": "other", "apiKeyValue": "foreign-secret"}], "pageSize": 20,
                     "pageNumber": 1, "total": 1})
    keys, wire = session("ApiKey", page)
    with pytest.raises(CloudResponseContractError):
        run(keys.list(team_id="ours").next_items())
    assert wire.calls[0][2] == {"teamID": "ours", "pageNumber": 1, "pageSize": 20}


def test_quota_translates_exact_units_and_never_substitutes_usage(session):
    quota, wire = session("Quota", response({"quota": {"tagValue": "team", "cpuCores": 2, "memoryGB": 3}}),
                          response({"quota": {"tagValue": "team"}, "usage": {"cpuCores": 0.125, "memoryGB": 1.5,
                          "createSandboxWithSnapshotConcurrency": 2, "scalingCpuCoresPerMinute": 0.25}}))
    with pytest.raises(PreviewUnsupportedError, match="whole GB"):
        run(quota.update(team_id="team", memory_size=1536))
    written = run(quota.update(team_id="team", memory_size=3072, cpu=2.0, scaling_cpu_per_minute=None))
    assert written.quota.memory_size == 3072
    assert written.usage is UNSET
    used = run(quota.get_info(team_id="team")).usage
    assert (used.cpu, used.memory_size, used.create_sandbox_concurrency, used.scaling_cpu_per_minute) == (
        0.125, 1536, 2, 0.25)
    assert wire.calls == [("UpdateQuota", {}, {}, {"tagValue": "team", "cpuCores": 2, "memoryGB": 3,
                                                     "scalingCpuCoresPerMinute": None}),
                          ("DescribeQuota", {}, {"tagValue": "team"}, UNSET)]


def test_snapshot_tags_preserve_optional_parts_and_embedded_errors(session):
    snapshots, wire = session("Snapshot", response({"snapshots": [{"snapshotID": "snap", "teamID": "ours",
                                    "resourceTags": [{"tagKey": "K", "tagValue": "V"}]}]}),
                              response({"success": False, "httpStatusCode": 403, "message": "denied"}))
    row, = run(snapshots.list(team_id="ours", resource_tags=[{"tag_key": "K"}]).next_items())
    assert (row.snapshot_id, row.resource_tags[0].tag_key) == ("snap", "K")
    assert wire.calls[0][2] == {"teamID": "ours", "maxResults": 20, "resourceTags": [{"key": "K"}]}
    with pytest.raises(CloudApiError):
        run(snapshots.get_info("snap", team_id="ours"))
    for key, value in (("client_token", "token"), ("snapshot_retention", 3600)):
        with pytest.raises(PreviewUnsupportedError):
            run(snapshots.create(team_id="ours", sandbox_id="s", **{key: value}))
    assert len(wire.calls) == 2


def test_volume_restructuring_and_write_only_juicefs_token(session):
    payload = {"volume": {"teamID": "t", "volumeID": "v", "volumeName": "work",
                          "juiceFSVolumeConfig": {"volumeName": "fs", "baseURL": "https://host", "token": "private"},
                          "mountConfig": {"role": "role", "vpcConfig": {"vpcId": "vpc", "securityGroupId": "sg", "vSwitchIds": ["switch"]}}}}
    volumes, wire = session("Volume", response(payload, 201))
    result = run(volumes.create(team_id="t", name="work", role="role",
        vpc_config={"vpc_id": "vpc", "security_group_id": "sg", "v_switch_ids": ["switch"]},
        juice_fs_volume_config={"name": "fs", "base_url": "https://host", "token": "private"}))
    assert result.api_metadata.status_code == 201
    assert (result.volume.name, result.volume.role, result.volume.vpc_config.v_switch_ids) == ("work", "role", ["switch"])
    store = result.volume.juice_fs_volume_config
    assert store.name == "fs" and store.base_url == "https://host"
    assert not hasattr(store, "token") and "token" not in store.extra_fields
    assert wire.calls[0][3] == {"volumeName": "work", "teamID": "t", "mountConfig": payload["volume"]["mountConfig"],
                               "juiceFSVolumeConfig": payload["volume"]["juiceFSVolumeConfig"]}
    with pytest.raises(PreviewUnsupportedError):
        run(volumes.update("v", team_id="t", role="replacement"))
    assert len(wire.calls) == 1


def test_cache_and_warm_pool_keep_template_identity_and_zero_capacity(session):
    cache, cache_wire = session("TemplateCache", response({"templateCache": {"teamID": "t", "templateID": "tpl",
                                                                             "progress": 0}}))
    result = run(cache.get_info("tpl", team_id="t"))
    assert (result.template_cache.template_id, result.template_cache.progress) == ("tpl", 0)
    assert cache_wire.calls[0][1:3] == ({"templateID": "tpl"}, {"teamID": "t"})
    pools, pool_wire = session("WarmPool", response({"warmPool": {"teamID": "t", "templateID": "tpl", "ready": 0}}))
    pool = run(pools.get_info(team_id="t", template_id="tpl")).warm_pool
    assert pool.template_id == "tpl" and pool.ready == 0
    assert pool_wire.calls[0][1] == {"templateID": "tpl", "teamID": "t"}


@pytest.mark.parametrize("wire, attr, valid", [
    ("ready", "ready", 0),
    ("preparing", "preparing", 0),
    ("releasing", "releasing", 0),
    ("capacityObservedTime", "capacity_observed_time", "2026-12-05T00:00:00Z"),
    ("currentError", "current_error", ""),
])
def test_warm_pool_optional_observations_preserve_null_absence_and_values(session, wire, attr, valid):
    identity = {"teamID": "t", "templateID": "tpl"}
    pool, transport = session("WarmPool", *(
        response({"warmPool": {**identity, **observation}})
        for observation in ({wire: None}, {}, {wire: valid}, {wire: []})
    ))

    def get():
        return run(pool.get_info("tpl", team_id="t")).warm_pool

    assert getattr(get(), attr) is None
    assert getattr(get(), attr) is UNSET
    assert getattr(get(), attr) == valid
    with pytest.raises(CloudResponseContractError) as error:
        get()
    assert error.value.field_path == "$.warmPool." + wire
    assert len(transport.calls) == 4


def test_warm_pool_rejects_invalid_nonnullable_fields_and_foreign_identity(session):
    pool, _ = session("WarmPool", response({"warmPool": {
        "teamID": "t", "templateID": "tpl", "targetCapacity": None}}),
        response({"warmPool": {"teamID": "foreign", "templateID": "tpl", "ready": None}}))
    with pytest.raises(CloudResponseContractError) as counter:
        run(pool.get_info("tpl", team_id="t"))
    assert counter.value.field_path == "$.warmPool.targetCapacity"
    with pytest.raises(CloudResponseContractError) as foreign:
        run(pool.get_info("tpl", team_id="t"))
    assert foreign.value.field_path == "$.warmPool.teamID"


@pytest.mark.parametrize("family, options, payload", [
    ("ApiKey", {"team_id": "t", "name": "k"}, {"apiKey": {"teamID": "t"}}),
    ("Team", {"name": "team"}, {"team": {}}),
    ("Volume", {"team_id": "t", "name": "work",
                "oss_volume_config": {"bucket_name": "bucket", "endpoint": "endpoint"}}, {"volume": {"teamID": "t"}}),
    ("TemplateCache", {"team_id": "t", "template_id": "template"}, {"templateCache": {"teamID": "t"}}),
    ("WarmPool", {"team_id": "t", "template_id": "template",
                  "capacity_policy": {"min_ready_sandboxes": 1}}, {"warmPool": {"templateID": "template"}}),
])
def test_incomplete_resource_receipt_cannot_claim_a_successful_identity(session, family, options, payload):
    service, _ = session(family, response(payload))
    with pytest.raises(CloudResponseContractError):
        run(service.create(**options))


@pytest.mark.parametrize("total,count", [(0, 1), (1, 0), (5, 1), (21, 19)])
def test_numbered_paginator_rejects_contradictory_totals(session, total, count):
    service, _ = session("Team", response({"teams": [{"teamID": str(i)} for i in range(count)],
                                         "pageNumber": 1, "pageSize": 20, "total": total}))
    with pytest.raises(CloudResponseContractError, match="pagination"):
        run(service.list().next_items())


def test_receipt_uses_header_id_without_inventing_body_fields(session):
    teams, _ = session("Team", response({"team": {"teamID": "t"}}))
    record = run(teams.get_info("t"))
    assert record.request_id == record.api_metadata.request_id == "request"
    assert record.code is UNSET and record.message is UNSET


def test_qos_uses_only_a_literal_the_service_reported(session):
    teams, _ = session("Team", response({"team": {"teamID": "t", "plan": "performance"}}))
    assert run(teams.get_info("t")).team.qos == "performance"


@pytest.mark.parametrize("team", ["", " "])
def test_required_path_scope_cannot_turn_into_an_empty_native_body(session, team):
    cache, wire = session("TemplateCache")
    with pytest.raises(ValueError, match="team_id"):
        run(cache.create(team_id=team, template_id="tpl"))
    assert wire.calls == []
