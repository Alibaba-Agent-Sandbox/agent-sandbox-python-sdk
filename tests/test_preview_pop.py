"""Public calls against independent examples of current-service requests and responses."""

import asyncio
import inspect

import pytest

from agent_sandbox_sdk import AgentSandbox, CloudApiError, CloudResponseContractError, PaginationContractError, PreviewUnsupportedError, UNSET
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
    assert (row.name, row.team_id, row.qos) == ("shared-name", "t", "pro")
    assert not hasattr(row, "team_name")
    assert first.last_result.max_results == 1
    assert first.last_result.next_token == first.next_token
    assert first.next_token == "2"
    second = team.list(name="shared-name", max_results=1, next_token=first.next_token)
    assert run(second.next_items())[0].name == "shared-name"
    assert not second.has_next
    assert [c[2] for c in wire.calls] == [
        {"teamName": "shared-name", "pageSize": 1},
        {"teamName": "shared-name", "pageSize": 1, "pageNumber": "2"},
    ]


def test_team_forwards_new_qos_values(session):
    team, wire = session("Team", response({"team": {"teamID": "t", "plan": "performance"}}))
    assert run(team.create(name="new", qos="performance")).team.qos == "performance"
    assert wire.calls[0][3]["plan"] == "performance"


def test_foreign_key_never_reaches_caller_or_rotates(session):
    foreign = response({"apiKey": {"teamID": "other", "apiKeyID": "key", "apiKeyValue": "foreign-secret"}})
    keys, wire = session("ApiKey", foreign, foreign)
    for method in (keys.get_info, keys.reset):
        with pytest.raises(CloudResponseContractError) as caught:
            run(method("key", team_id="ours"))
        assert "foreign-secret" not in str(caught.value)
    assert [call[0] for call in wire.calls] == ["DescribeApiKey", "DescribeApiKey"]


@pytest.mark.parametrize("options, entity", [
    ({}, UNSET),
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
    assert wire.calls[0][2] == {"teamID": "ours"}


@pytest.mark.parametrize("action", ["create", "list", "get_info"])
@pytest.mark.parametrize("scope", [{}, {"teamID": None}, {"teamID": "other"}], ids=["missing", "null", "foreign"])
def test_api_key_scoped_receipt_requires_confirmed_team(session, action, scope):
    record = {"apiKeyID": "key", "apiKeyValue": "synthetic-secret", **scope}
    payload = {"apiKey": record}
    if action == "list":
        payload = {
            "apiKeys": [{"apiKeyID": "verified-key", "teamID": "ours"}, record],
            "pageNumber": 1, "pageSize": 2, "total": 2,
        }
    keys, wire = session("ApiKey", response(payload))
    with pytest.raises(CloudResponseContractError) as caught:
        if action == "list":
            run(keys.list(team_id="ours").next_items())
        elif action == "get_info":
            run(keys.get_info("key", team_id="ours"))
        else:
            run(keys.create(team_id="ours", name="owned-key-name"))
    assert caught.value.field_path.endswith(".teamID")
    assert caught.value.request_id == "request"
    assert "synthetic-secret" not in str(caught.value)
    if action == "create":
        assert wire.calls == [("CreateApiKey", {}, {}, {"teamID": "ours", "apiKeyName": "owned-key-name"})]
    elif action == "list":
        assert wire.calls == [("ListApiKeys", {}, {"teamID": "ours"}, UNSET)]
    else:
        assert wire.calls == [("DescribeApiKey", {"apiKeyID": "key"}, {}, UNSET)]


def test_api_key_signed_by_id_without_team_accepts_sparse_receipt(session):
    keys, wire = session("ApiKey", response({"apiKey": {"apiKeyID": "key", "apiKeyValue": "synthetic-value"}}))
    result = run(keys.get_info("key"))
    assert result.api_key.team_id is UNSET
    assert result.api_key.api_key_value == "synthetic-value"
    assert wire.calls == [("DescribeApiKey", {"apiKeyID": "key"}, {}, UNSET)]


@pytest.mark.parametrize("operation, action", [("update", "UpdateApiKey"), ("reset", "ResetApiKey")])
def test_api_key_scoped_mutation_accepts_sparse_receipt_after_verified_team(session, operation, action):
    checked = response({"apiKey": {"teamID": "ours", "apiKeyID": "key"}})
    changed = response({"apiKey": {"apiKeyID": "key"}})
    keys, wire = session("ApiKey", checked, changed)
    result = run(getattr(keys, operation)("key", team_id="ours"))
    assert result.api_key.api_key_id == "key"
    assert result.api_key.team_id is UNSET
    assert [call[0] for call in wire.calls] == ["DescribeApiKey", action]


def test_quota_memory_conversion_keeps_unlimited_distinct(session):
    quota, wire = session("Quota", response({"quota": {"tagValue": "t"}}), response({"quota": {"tagValue": "t"}}))
    with pytest.raises(PreviewUnsupportedError, match="unlimited"):
        run(quota.update(team_id="t", memory_size=-1024))
    for size in (-1, -2048):
        run(quota.update(team_id="t", memory_size=size))
    assert [call[3]["memoryGB"] for call in wire.calls] == [-1, -2]


def test_quota_preserves_signed_service_values(session):
    quota, _ = session("Quota", response({"quota": {"tagValue": "team", "memoryGB": -2},
                                          "usage": {"memoryGB": -0.5}}))
    result = run(quota.get_info(team_id="team"))
    assert (result.quota.memory_size, result.usage.memory_size) == (-2048, -512)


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
    assert wire.calls[0][2] == {"teamID": "ours", "resourceTags": [{"key": "K"}]}
    with pytest.raises(CloudApiError):
        run(snapshots.get_info("snap", team_id="ours"))
    for key, value in (("client_token", "token"), ("snapshot_retention", 3600)):
        with pytest.raises(TypeError, match=key):
            run(snapshots.create(team_id="ours", sandbox_id="s", **{key: value}))
    assert len(wire.calls) == 2


def test_nullable_volume_role_preserves_other_wire_types():
    invalid = {"mountConfig": {"role": None}, "ossVolumeConfig": {"readOnly": "invalid"}}
    with pytest.raises(ValueError, match="ossVolumeConfig.readOnly"):
        validate_native_request("UpdateVolume", {"volumeID": "v"}, {"teamID": "t"}, invalid)


def test_volume_restructuring_and_returned_juicefs_token(session):
    payload = {"volume": {"teamID": "t", "volumeID": "v", "volumeName": "work",
                          "juiceFSVolumeConfig": {"volumeName": "fs", "baseURL": "https://host", "token": "private"},
                          "mountConfig": {"role": "role", "vpcConfig": {"vpcId": "vpc", "securityGroupId": "sg", "vSwitchIds": ["switch"]}}}}
    volumes, wire = session("Volume", response(payload, 201), response(payload))
    result = run(volumes.create(team_id="t", name="work", role="role",
        vpc_config={"vpc_id": "vpc", "security_group_id": "sg", "v_switch_ids": ["switch"]},
        juice_fs_volume_config={"name": "fs", "base_url": "https://host", "token": "private"}))
    assert result.api_metadata.status_code == 201
    assert (result.volume.name, result.volume.role, result.volume.vpc_config.v_switch_ids) == ("work", "role", ["switch"])
    store = result.volume.juice_fs_volume_config
    assert store.name == "fs" and store.base_url == "https://host"
    assert store.token == "private" and "private" not in repr(store)
    assert wire.calls[0][3] == {"volumeName": "work", "teamID": "t", "mountConfig": payload["volume"]["mountConfig"],
                               "juiceFSVolumeConfig": payload["volume"]["juiceFSVolumeConfig"]}
    run(volumes.update("v", team_id="t", role="replacement"))
    assert wire.calls[1][3] == {"mountConfig": {"role": "replacement"}}


@pytest.mark.parametrize("family, options, payload", [
    ("ApiKey", {"team_id": "t", "name": "k"}, {"apiKey": {"teamID": "t"}}),
    ("Team", {"name": "team"}, {"team": {}}),
    ("Volume", {"team_id": "t", "name": "work",
                "oss_volume_config": {"bucket_name": "bucket", "endpoint": "endpoint"}}, {"volume": {"teamID": "t"}}),
])
def test_incomplete_resource_receipt_cannot_claim_a_successful_identity(session, family, options, payload):
    service, _ = session(family, response(payload))
    with pytest.raises(CloudResponseContractError):
        run(service.create(**options))


@pytest.mark.parametrize("family,field", [("Team", "teams"), ("ApiKey", "apiKeys")])
@pytest.mark.parametrize("requested,number,total,count", [(8, 2, 22, 2), (1, 1, 0, 1), (1, 1, 5, 6), (1, 1, 40, 21)])
def test_numbered_paginator_preserves_rows_and_uses_returned_page(session, family, field, requested, number, total, count):
    rows = [{"teamID": str(i)} if family == "Team" else {"teamID": "t", "apiKeyID": str(i)} for i in range(count)]
    payload = {field: rows, "pageNumber": number, "pageSize": 20, "total": total}
    service, _ = session(family, response(payload), response(payload))
    pages = service.list(page_number=requested)
    assert len(run(pages.next_items())) == count
    assert pages.last_metadata.envelope_fields["pageNumber"] == number
    if total == 40:
        assert pages.next_token == "2"
        with pytest.raises(PaginationContractError, match="previously used cursor"):
            run(pages.next_items())
    else:
        assert not pages.has_next and pages.next_token is None


@pytest.mark.parametrize("family,field", [("Team", "teams"), ("ApiKey", "apiKeys")])
@pytest.mark.parametrize("start", [{"page_number": 2}, {"next_token": "2"}])
def test_numbered_repeated_start_stops_on_first_reply(session, family, field, start):
    service, wire = session(family, response({field: [], "pageNumber": 1, "pageSize": 1, "total": 2}))
    pages = service.list(**start)
    with pytest.raises(PaginationContractError) as caught:
        run(pages.next_items())
    assert not pages.has_next and caught.value.last_result is pages.last_result
    assert [call[2] for call in wire.calls] == [{"pageNumber": start.get("page_number", "2")}]


def test_numbered_pages_use_the_page_size_returned_by_the_service(session):
    service, wire = session("Team", team_page(1, 2, "one"), team_page(2, 2, "two"))
    pages = service.list(max_results=0, page_number=0)
    assert run(pages.next_items())[0].name == "one"
    assert pages.next_token == "2" and pages.last_result.max_results == 1
    assert run(pages.next_items())[0].name == "two" and not pages.has_next
    assert [call[2] for call in wire.calls] == [
        {"pageNumber": 0, "pageSize": 0}, {"pageNumber": "2", "pageSize": 0}]


@pytest.mark.parametrize("total", [10_000, 10_001])
@pytest.mark.parametrize("family", ["Team", "ApiKey"])
def test_numbered_pages_use_service_totals_past_page_10000(session, family, total):
    args = {"max_results": 1}
    if family == "Team":
        def page(number):
            return team_page(number, total, "last")
    else:
        args["team_id"] = "t"

        def page(number):
            return response({"apiKeys": [{"apiKeyID": "last", "teamID": "t"}],
                             "pageNumber": number, "pageSize": 1, "total": total})

    service, wire = session(family, page(1), page(9999), page(10_000), page(10_001))
    first = service.list(**args)
    assert len(run(first.next_items())) == 1
    # Start at the boundary without fetching 9,998 unrelated fixture pages.
    assert first.next_token == "2"
    pages = service.list(**args, next_token="9999")
    assert len(run(pages.next_items())) == 1
    assert pages.next_token == "10000"
    assert len(run(pages.next_items())) == 1
    if total > 10_000:
        assert pages.next_token == "10001"
        assert len(run(pages.next_items())) == 1
    assert not pages.has_next and pages.next_token is None
    assert pages.last_result.next_token is UNSET
    assert pages.last_metadata.envelope_fields["total"] == total
    assert [c[2].get("pageNumber") for c in wire.calls] == [None, *map(str, range(9999, total + 1))]


def test_receipt_uses_header_id_without_inventing_body_fields(session):
    teams, _ = session("Team", response({"team": {"teamID": "t"}}))
    record = run(teams.get_info("t"))
    assert record.request_id == record.api_metadata.request_id == "request"
    assert record.code is record.message is None


def test_receipts_preserve_body_values_and_default_only_absent_fields(session):
    body = {"team": {"teamID": "t"}}
    teams, _ = session("Team", (200, {}, body), response(body),
                       response({**body, "code": "200", "message": "", "requestId": "body-id"}),
                       response({**body, "requestId": ""}))
    created = run(teams.create(name="reports"))
    assert created.code is created.message is created.request_id is None
    assert created.api_metadata.request_id is UNSET
    from_header = run(teams.get_info("t"))
    assert (from_header.code, from_header.message, from_header.request_id) == (None, None, "request")
    from_body = run(teams.get_info("t"))
    assert (from_body.code, from_body.message, from_body.request_id) == ("200", "", "body-id")
    assert run(teams.get_info("t")).request_id == "request"


def test_delete_keeps_a_header_only_acknowledgement_empty(session):
    snapshots, _ = session("Snapshot", response({}))
    deleted = run(snapshots.delete("snap", team_id="t"))
    assert deleted == {} and deleted.get("request_id") is None
    assert (deleted.code, deleted.message, deleted.request_id) == (None, None, "request")


def test_unknown_returned_team_qos_remains_readable(session):
    teams, _ = session("Team", response({"team": {"teamID": "t", "plan": "next-tier"}}))
    assert run(teams.get_info("t")).team.qos == "next-tier"


@pytest.mark.parametrize("team", ["", " "])
def test_required_path_scope_cannot_turn_into_an_empty_native_body(session, team):
    snapshots, wire = session("Snapshot")
    with pytest.raises(ValueError, match=r"team(?:Id|_id)"):
        run(snapshots.create("s", team_id=team))
    assert wire.calls == []


def native_template(tid="tpl", generation=2, **values):
    return {"templateID": tid, "teamID": "team", "name": "python", "status": {"state": "ready"},
            "runtimeConfig": {"sandboxConfig": {"generation": generation, "image": "registry/base"}},
            **values}


def test_template_create_and_read_preserve_independent_runtime_and_build_settings(session):
    native = native_template(runtimeConfig={
        "cpu": 4, "memorySize": 4096, "internetAccess": False, "vpcBindings": ["vp-1"],
        "vpcConfig": {"vpcId": "egress-vpc"}, "sandboxConfig": {
            "generation": 2, "image": "registry/base",
            "registryConfig": {"authConfig": {"password": "must-not-escape"},
                               "networkConfig": {"vpcId": "image-vpc", "privateField": "secret"}}}})
    templates, wire = session("Template", response({"templateID": "tpl"}), response(native))
    result = run(templates.create("python", team_id="team", runtime_config={
        "allow_internet_access": False, "allowed_vpcs": None, "egress_vpc_config": {"vpc_id": "egress-vpc"},
    }, build_config={"image": "registry/base", "vpc_config": {"vpc_id": "image-vpc"},
                     "registry_config": {"auth_config": {"user_name": "reader", "password": "test-secret"}}}))
    assert wire.calls[0] == ("CreateTemplate", {}, {}, {
        "teamID": "team", "name": "python", "runtimeConfig": {
            "internetAccess": False, "vpcBindings": None, "vpcConfig": {"vpcId": "egress-vpc"},
            "sandboxConfig": {"generation": 2, "image": "registry/base", "registryConfig": {
                "authConfig": {"userName": "reader", "password": "test-secret"}, "networkConfig": {"vpcId": "image-vpc"}}}}})
    assert (result.template.template_id, result.template.name, result.template.resource_tags) == ("tpl", UNSET, UNSET)
    assert (result.code, result.message, result.request_id) == (None, None, "request")
    item = run(templates.get_info("tpl", team_id="team")).template
    assert (item.team_id, item.runtime_config.cpu, item.runtime_config.allowed_vpcs) == ("team", 4, ["vp-1"])
    assert item.runtime_config.egress_vpc_config.vpc_id == "egress-vpc"
    assert item.build_config.network_config.vpc_id == "image-vpc"
    assert item.build_config.extra_fields == {} and item.build_config.network_config.extra_fields == {}
    assert not hasattr(item, "qos")
    assert item.resource_tags is UNSET
    assert len(wire.calls) == 2


def test_template_pagination_returns_one_service_page_and_keeps_real_resume_token(session):
    pages, wire = session("Template",
        response({"templates": [native_template("one", 1), native_template("two")], "nextToken": "p+1"}),
        response({"templates": [native_template("old", 1)], "maxResults": 1, "nextToken": "p/2"}),
        response({"templates": [native_template("layer", 1, templateType="layer")], "nextToken": "p3"}),
        response({"templates": [native_template("three")] }))
    listing = pages.list(team_id="team", max_results=2, resource_tags=[{"tag_key": "p"}])
    assert [(item.template_id, item.template_type) for item in run(listing.next_items())] == [
        ("one", "default"), ("two", "default")]
    assert listing.next_token == "p+1"
    page = listing.last_result
    assert (page.code, page.message, page.request_id) == (None, None, "request")
    assert page.max_results is UNSET
    old, = run(listing.next_items())
    assert old.template_id == "old" and old.runtime_config.sandbox_config.generation == 1
    assert listing.last_result.max_results == 1
    assert listing.next_token == "p/2"
    assert [(item.template_id, item.template_type) for item in run(listing.next_items())] == [
        ("layer", "layer")]
    assert listing.next_token == "p3"
    assert [item.template_id for item in run(listing.next_items())] == ["three"]
    assert not listing.has_next
    assert [query for _, _, query, _ in wire.calls] == [
        {"teamID": "team", "resourceTags": [{"key": "p"}], "maxResults": limit,
         **({"nextToken": token} if token else {})}
        for limit, token in [(2, None), (2, "p+1"), (2, "p/2"), (2, "p3")]]


def test_template_create_filter_and_read_tag_shapes_and_present_storage_state(session):
    tags = [{"tag_key": "project", "tag_value": "demo"}]
    stored = native_template(
        resourceTags=[{"tagKey": "project", "tagValue": "demo"}],
        buildConfig={"installStorageClients": False, "registryConfig": {"authConfig": {"password": "hidden"}}},
    )
    templates, wire = session("Template", response({"templateID": "tpl"}), response(stored),
                              response({"templates": [stored]}), response(native_template()))
    run(templates.create("demo", team_id="team", build_config={"image": "r/img", "install_storage_clients": False},
                         resource_tags=tags))
    assert wire.calls[0][3]["resourceTags"] == [{"key": "project", "value": "demo"}]
    assert wire.calls[0][3]["buildConfig"] == {"installStorageClients": False}
    detail = run(templates.get_info("tpl", team_id="team")).template
    listed, = run(templates.list(team_id="team", resource_tags=tags).next_items())
    for item in (detail, listed):
        assert [(tag.tag_key, tag.tag_value) for tag in item.resource_tags] == [("project", "demo")]
        assert item.build_config.install_storage_clients is False and not item.build_config.extra_fields
    assert wire.calls[2][2]["resourceTags"] == [{"key": "project", "value": "demo"}]
    assert run(templates.get_info("tpl", team_id="team")).template.build_config.install_storage_clients is UNSET


def test_template_list_rejects_repeated_native_cursor_and_cross_team_row(session):
    templates, _ = session("Template", response({"templates": [], "nextToken": "p1"}),
                           response({"templates": [], "nextToken": "p1"}),
                           response({"templates": [native_template(teamID="another-team")]}))
    listing = templates.list(team_id="team")
    assert run(listing.next_items()) == []
    with pytest.raises(PaginationContractError, match="previously used cursor"):
        run(listing.next_items())
    with pytest.raises(CloudResponseContractError, match="teamID"):
        run(templates.list(team_id="team").next_items())


@pytest.mark.parametrize(("row", "method", "error"), [
    (native_template(templateID="other"), "delete", CloudResponseContractError),
    (native_template(teamID="other"), "update", CloudResponseContractError),
])
def test_template_write_checks_immutable_target_and_type_before_mutation(session, row, method, error):
    templates, wire = session("Template", response(row))
    options = {"runtime_config": {"memory_size": 3072}} if method == "update" else {}
    with pytest.raises(error):
        run(getattr(templates, method)("tpl", team_id="team", **options))
    assert [name for name, *_ in wire.calls] == ["GetTemplate"]


def test_template_update_accepts_empty_binding_list_and_preserves_server_rejections(session):
    templates, wire = session("Template", response(native_template()), response({"templateID": "tpl"}),
                               response(native_template(templateType="layer")),
                               response({"Code": "LayerInUse"}, 409))
    result = run(templates.update("tpl", team_id="team", runtime_config={"allowed_vpcs": []}))
    assert wire.calls[1] == ("UpdateTemplate", {"templateID": "tpl"}, {"teamID": "team"},
                              {"runtimeConfig": {"vpcBindings": []}})
    assert result.template.template_id == "tpl" and result.template.status is UNSET
    with pytest.raises(CloudApiError) as caught:
        run(templates.delete("tpl", team_id="team"))
    assert caught.value.status_code == 409 and caught.value.code == "LayerInUse"


def test_template_limits_reject_unrepresentable_options_before_io(session):
    templates, wire = session("Template")
    with pytest.raises(ValueError, match="qos"):
        run(templates.update("tpl", team_id="team", qos=None))
    for options in ({"runtime_config": None, "build_config": {"steps": None}},
                    {"build_config": {"registry_config": None, "network_config": None}}):
        with pytest.raises(PreviewUnsupportedError):
            run(templates.update("tpl", team_id="team", **options))
    with pytest.raises(TypeError, match="client_token"):
        run(templates.create("test", team_id="team", build_config={"image": "base"}, client_token="retry"))
    assert wire.calls == []


@pytest.mark.parametrize("options, expected", [
    ({"runtime_config": None, "build_config": None}, {"runtimeConfig": None, "buildConfig": None}),
    ({"runtime_config": {}, "build_config": {}}, {"runtimeConfig": {}, "buildConfig": {}}),
    ({"runtime_config": None, "build_config": {"install_storage_clients": False}},
     {"runtimeConfig": None, "buildConfig": {"installStorageClients": False}}),
    ({"runtime_config": {"cpu": None, "memory_size": None, "egress_vpc_config": None,
                         "log_config": {"project": None}, "allow_internet_access": False}},
     {"runtimeConfig": {"cpu": None, "memorySize": None, "vpcConfig": None,
                        "logConfig": {"project": None}, "internetAccess": False}}),
    ({"build_config": {"steps": None, "registry_config": None, "install_storage_clients": None}},
     {"runtimeConfig": {"sandboxConfig": {"steps": None, "registryConfig": None}},
      "buildConfig": {"installStorageClients": None}}),
    ({"build_config": {"registry_config": {"auth_config": {"password": None}}, "network_config": None}},
     {"runtimeConfig": {"sandboxConfig": {"registryConfig": {"authConfig": {"password": None},
                                                             "networkConfig": None}}}}),
])
def test_template_update_preserves_explicit_nulls(session, options, expected):
    templates, wire = session("Template", response(native_template()), response({"code": "InvalidPatch"}, 400))
    with pytest.raises(CloudApiError) as caught:
        run(templates.update("tpl", team_id="team", **options))
    assert [call[0] for call in wire.calls] == ["GetTemplate", "UpdateTemplate"]
    assert wire.calls[-1] == ("UpdateTemplate", {"templateID": "tpl"}, {"teamID": "team"}, expected)
    assert (caught.value.code, caught.value.request_id) == ("InvalidPatch", "request")


def test_template_type_read_accepts_new_strings_and_preserves_page(session):
    rows = [native_template("one"), native_template("two", templateType=""),
            native_template("three", templateType="future"), native_template("four", templateType="layer")]
    # Even matching profile names, tags and sizes do not make a non-runtime type a managed member.
    for row in rows[2:]:
        row.update(name=f"abx_{row['templateID']}_2_4096", runtimeConfig={"cpu": 2, "memorySize": 4096},
                   resourceTags=[{"tagKey": "abx-profile-set", "tagValue": "a" * 32},
                                 {"tagKey": "abx-profile-sizes", "tagValue": "1x2048.2x4096"}])
    templates, wire = session("Template", response({"templates": rows, "nextToken": "more"}),
                              *(response(row) for row in rows))
    listing = templates.list(team_id="team")
    expected = ["default", "default", "future", "layer"]
    assert [item.template_type for item in run(listing.next_items())] == expected
    assert listing.next_token == "more" and listing.last_result.request_id == "request"
    for row, kind in zip(rows, expected):
        item = run(templates.get_info(row["templateID"], team_id="team")).template
        assert (item.template_type, item.name, item.profiles) == (kind, row["name"], UNSET)
    assert len(wire.calls) == 1 + len(rows)


@pytest.mark.parametrize("kind", ["future", ""])
def test_template_type_is_forwarded_without_profile_selection(session, kind):
    templates, wire = session("Template", response({"templateID": "tpl"}), response({"code": "InvalidType"}, 400))
    options = dict(team_id="team", template_type=kind, runtime_config={"cpu": 1, "memory_size": 2048})
    item = run(templates.create("test", **options)).template
    assert item.template_id == "tpl" and item.profiles is UNSET
    with pytest.raises(CloudApiError) as refusal:
        run(templates.create("test", **options))
    assert (refusal.value.code, refusal.value.request_id) == ("InvalidType", "request")
    assert wire.calls == [("CreateTemplate", {}, {}, {
        "name": "test", "teamID": "team", "templateType": kind,
        "runtimeConfig": {"cpu": 1, "memorySize": 2048},
    })] * 2


@pytest.mark.parametrize("value", [None, 123])
def test_invalid_template_type_is_not_defaulted(session, value):
    row = native_template(templateType=value)
    templates, _ = session("Template", response(row), response({"templates": [native_template("ok"), row]}))
    with pytest.raises(CloudResponseContractError) as detail:
        run(templates.get_info("tpl", team_id="team"))
    assert (detail.value.field_path, detail.value.request_id) == ("$.templateType", "request")
    with pytest.raises(CloudResponseContractError) as page:
        run(templates.list(team_id="team").next_items())
    assert (page.value.field_path, page.value.request_id) == ("$.templates[1].templateType", "request")


def test_layer_create_uses_image_registry_and_build_network_without_ordinary_generation(session):
    templates, wire = session("Template", response({"templateID": "layer1"}))
    item = run(templates.create("lib", team_id="team", template_type="layer",
                               runtime_config=None, build_config={"image": "r/lib"})).template
    assert item.template_id == "layer1" and item.template_type is UNSET
    assert wire.calls[0][3] == {"name": "lib", "teamID": "team", "templateType": "layer",
                                "runtimeConfig": {"sandboxConfig": {"image": "r/lib"}}}


@pytest.mark.parametrize("response_body", [{}, {"templateID": ""}, {"templateID": "wrong"}])
def test_template_write_requires_returned_identity(session, response_body):
    templates, wire = session("Template", response(native_template()), response(response_body))
    with pytest.raises(CloudResponseContractError, match="templateID"):
        run(templates.update("tpl", team_id="team", runtime_config={"cpu": 2}))
    assert [name for name, *_ in wire.calls] == ["GetTemplate", "UpdateTemplate"]


def test_native_team_qos_is_typed_and_preserved_on_page_changes(session):
    reply = response({"team": {"teamID": "t", "plan": "ent"}})
    team, wire = session("Team", reply, reply, team_page(1, 2, "one"), team_page(2, 2, "two"))
    assert run(team.create(name="name", qos="ent")).team.qos == "ent"
    assert run(team.update("t", qos="ent")).team.qos == "ent"
    pages = team.list(qos="pro", max_results=1)
    assert run(pages.next_items())[0].qos == "pro"
    assert pages.next_token == "2"
    assert run(team.list(qos="pro", max_results=1, next_token=pages.next_token).next_items())[0].name == "two"
    assert wire.calls[0][3] == {"teamName": "name", "plan": "ent"}
    assert wire.calls[1][3] == {"plan": "ent"}
    assert [c[2] for c in wire.calls[2:]] == [
        {"plan": "pro", "pageSize": 1}, {"plan": "pro", "pageSize": 1, "pageNumber": "2"},
    ]


def test_copy_destination_and_source_are_separate_in_template_writes(session):
    reply = response({"templateID": "tpl"})
    native = native_template(runtimeConfig={"sandboxConfig": {
        "generation": 2, "acrInstanceId": "source-acr", "image": "source/image",
        "registryConfig": {"authConfig": {"password": "source-secret"}}}},
        buildConfig={"copy": {"registryConfig": {"authConfig": {"password": "target-secret"}}}})
    templates, wire = session("Template", reply, response(native), reply, response(native))
    source = {"image": "source/image", "acr_instance_id": "source-acr", "registry_type": "acree"}
    target = {"enabled": False, "image": "target/image", "registry_type": "acree",
              "acr_instance_id": "target-acr", "registry_config": {
                  "auth_config": {"user_name": "writer", "password": "target-secret"},
                  "network_config": {"vpc_id": "target-vpc"}, "cert_config": {"insecure": False}}}
    build = {**source, "copy": target}
    run(templates.create("demo", team_id="team", build_config={
        **build, "vpc_config": {"vpc_id": "source-vpc"},
        "registry_config": {"auth_config": {"password": "source-secret"}}}))
    run(templates.update("tpl", team_id="team", qos="std", build_config={**build, "os_type": "linux-amd64"}))
    source_wire = {"image": "source/image", "acrInstanceId": "source-acr", "registryType": "acree"}
    target_wire = {"enabled": False, "image": "target/image", "acrInstanceId": "target-acr", "registryType": "acree",
                   "registryConfig": {"authConfig": {"userName": "writer", "password": "target-secret"},
                                      "networkConfig": {"vpcId": "target-vpc"}, "certConfig": {"insecure": False}}}
    assert wire.calls[0][3] == {
        "teamID": "team", "name": "demo", "runtimeConfig": {"sandboxConfig": {
            **source_wire, "generation": 2, "registryConfig": {
                "authConfig": {"password": "source-secret"}, "networkConfig": {"vpcId": "source-vpc"}}}},
        "buildConfig": {"copy": target_wire}}
    assert wire.calls[2][3] == {"plan": "std", "runtimeConfig": {
        "sandboxConfig": {**source_wire, "osType": "linux-amd64"}}, "buildConfig": {"copy": target_wire}}
    result = run(templates.get_info("tpl", team_id="team")).template.build_config
    assert (result.acr_instance_id, result.image, result.extra_fields) == ("source-acr", "source/image", {})
    assert result.copy.enabled is UNSET and result.copy.extra_fields == {}
    assert not hasattr(result, "registry_config")


def test_quota_and_key_rules_are_evaluated_by_the_service(session):
    quota, wire = session("Quota", response({"quota": {"tagValue": "team"}}))
    run(quota.update(team_id="team", cpu=-1, scaling_cpu_per_minute=-2))
    assert wire.calls[0][3] == {"tagValue": "team", "cpuCores": -1, "scalingCpuCoresPerMinute": -2}
    keys, wire = session("ApiKey", response({"apiKey": {"apiKeyID": "k"}}))
    rule = [{"ip_address": "192.0.2.1"}]
    run(keys.update("k", ip_whitelist=rule, ip_blacklist=rule))
    expected = [{"ipAddress": "192.0.2.1"}]
    assert wire.calls[0][3] == {"ipWhitelist": expected, "ipBlacklist": expected}


def test_empty_copy_and_source_registry_reach_pop(session):
    templates, wire = session("Template", response({"templateID": "tpl"}))
    run(templates.create("demo", team_id="team", build_config={"image": "img", "copy": {}}))
    assert wire.calls[0][3]["buildConfig"] == {"copy": {}}
    templates, wire = session("Template", response({"templateID": "tpl"}))
    run(templates.create("demo", team_id="team", build_config={"image": "img", "registry_type": "acree"}))
    sandbox = wire.calls[0][3]["runtimeConfig"]["sandboxConfig"]
    assert sandbox["registryType"] == "acree" and "acrInstanceId" not in sandbox


def test_current_native_model_fields_survive_projection(session):
    keys, _ = session("ApiKey", response({"apiKey": {"apiKeyID": "k", "teamID": "t", "teamPlan": "pro"}}))
    assert run(keys.get_info("k", team_id="t")).api_key.team_qos == "pro"
    volumes, _ = session("Volume", response({"volume": {"volumeID": "v", "teamID": "t", "userID": "owner"}}))
    assert run(volumes.get_info("v", team_id="t")).volume.user_id == "owner"


def test_service_decides_quota_integer_range(session):
    quota, wire = session("Quota", response({"Code": "InvalidParameter"}, 400))
    with pytest.raises(CloudApiError) as rejected:
        run(quota.update(team_id="t", cpu=2**32, memory_size=2**41))
    assert wire.calls[0][3]["memoryGB"] == 2**31
    assert wire.calls[0][3]["cpuCores"] == 2**32
    assert rejected.value.request_id == "request"


def test_snapshot_response_fields_and_list_count(session):
    envelope = {"snapshot": {"teamID": "ours", "snapshotID": "snap"}, "success": True, "httpStatusCode": 200}
    snapshots, _ = session("Snapshot", response(envelope, 201), response(envelope),
                           response({"snapshots": [], "requestId": "snap-page", "code": "200",
                                     "message": "", "totalCount": 0}), response({"snapshots": []}))
    made = run(snapshots.create(team_id="ours", sandbox_id="source", name="snap"))
    read = run(snapshots.get_info("snap", team_id="ours"))
    for result in (made, read):
        assert result.api_metadata.envelope_fields == {"success": True, "httpStatusCode": 200}
    assert made.api_metadata.status_code == 201
    pages = snapshots.list(team_id="ours")
    assert run(pages.next_items()) == []
    page = pages.last_result
    assert (page.request_id, page.code, page.message, page.total_count) == ("snap-page", "200", "", 0)
    pages = snapshots.list(team_id="ours", name="named")
    assert run(pages.next_items()) == []
    assert pages.last_result.total_count is UNSET


@pytest.mark.parametrize("body_id", [UNSET, None, "", "  ", "body-id"])
def test_template_delete_reads_returned_status_and_request_id(session, body_id):
    payload = {"code": "200", "message": "ok", "success": True, "httpStatusCode": 200,
               "unexpectedField": "outside-the-public-receipt"}
    if body_id is not UNSET:
        payload["requestId"] = body_id
    templates, wire = session("Template", response(native_template(requestId="detail-id")), response(payload))
    result = run(templates.delete("tpl", team_id="team"))
    expected_id = "body-id" if body_id == "body-id" else "request"
    assert result.request_id == result.api_metadata.request_id == expected_id
    assert (result.code, result.message) == ("200", "ok")
    assert result.extra_fields == {"success": True, "httpStatusCode": 200}
    assert [call[0] for call in wire.calls] == ["GetTemplate", "DeleteTemplate"]


@pytest.mark.parametrize("failure_fields", [{"success": False}, {"httpStatusCode": 403}])
def test_template_delete_rejects_explicit_business_failure_on_http_200(session, failure_fields):
    payload = {"code": "200", "message": "refused", "requestId": "delete-id", **failure_fields}
    templates, wire = session("Template", response(native_template()), response(payload))
    with pytest.raises(CloudApiError) as rejected:
        run(templates.delete("tpl", team_id="team"))
    error = rejected.value
    assert type(error) is CloudApiError
    assert (error.status_code, error.request_id, error.message) == (200, "delete-id", "refused")
    assert [call[0] for call in wire.calls] == ["GetTemplate", "DeleteTemplate"]


def test_ordinary_template_requests_and_sparse_first_generation_receipts(session):
    row = native_template(generation=1, resourceTags=[{"tagKey": "abx-profile-set"}], status={},
                          buildConfig={"envdInject": {"enabled": False},
                                       "copy": {"enabled": True, "image": "r/destination", "registryType": "acr"}})
    tpl, wire = session("Template", response({"templateID": "id"}), response(native_template("id")),
                        response({"templateID": "id"}), response(native_template("id")), response({}),
                        response(row), response({"templates": [row]}))
    made = run(tpl.create("plain", runtime_config={"sandbox_config": {"generation": 1}},
                          build_config={"image": "r/image", "envd_inject": {"enabled": False}},
                          resource_tags=[{"tag_key": "abx-profile-set", "tag_value": "customer"}]))
    assert made.template.template_id == "id" and made.template.template_type is UNSET
    assert wire.calls[-1] == ("CreateTemplate", {}, {}, {"name": "plain",
        "resourceTags": [{"key": "abx-profile-set", "value": "customer"}],
        "runtimeConfig": {"sandboxConfig": {"generation": 1, "image": "r/image"}},
        "buildConfig": {"envdInject": {"enabled": False}}})
    updated = run(tpl.update("id", team_id="team", qos="pro",
                             runtime_config={"allowed_vpcs": None, "sandbox_config": {"generation": 2}}))
    assert updated.template.template_type is UNSET
    run(tpl.delete("id", team_id="team"))
    assert [action for action, *_ in wire.calls] == [
        "CreateTemplate", "GetTemplate", "UpdateTemplate", "GetTemplate", "DeleteTemplate"]
    assert wire.calls[2][3] == {"plan": "pro", "runtimeConfig": {"vpcBindings": None, "sandboxConfig": {"generation": 2}}}
    detail = run(tpl.get_info("tpl", team_id="team")).template
    listing = tpl.list(team_id="team")
    for item in (detail, *run(listing.next_items())):
        assert item.template_type == "default" and item.runtime_config.sandbox_config.generation == 1
        assert item.build_config.envd_inject.enabled is False and item.build_config.copy.image == "r/destination"
        assert item.build_config.copy.registry_type == "acr" and item.status.state is UNSET
        assert item.resource_tags[0].tag_key == "abx-profile-set" and item.resource_tags[0].tag_value is UNSET
    assert listing.last_result.max_results is UNSET and "maxResults" not in wire.calls[-1][2]


def test_template_list_keeps_physical_rows_with_incomplete_profile_tags(session):
    broken = native_template("tagged", name="abx_owned_1_2048_d",
                             resourceTags=[{"tagKey": "abx-profile-set", "tagValue": "a" * 32}])
    templates, _ = session("Template", response({"templates": [native_template("plain"), broken]}), response(broken))
    pages = templates.list(team_id="team")
    plain, tagged = run(pages.next_items())
    assert (plain.template_id, tagged.template_id, tagged.name) == ("plain", "tagged", broken["name"])
    assert tagged.resource_tags[0].tag_value == "a" * 32 and pages.last_result.request_id == "request"
    result = run(templates.get_info("tagged", team_id="team"))
    assert result.template.template_id == "tagged" and result.template.name == broken["name"]
    assert result.template.profiles is UNSET and result.request_id == "request"


def test_numbered_account_pages_and_key_id_only_writes(session):
    keys, wire = session("ApiKey", response({
        "apiKeys": [{"apiKeyID": "k", "lastModifiedTime": "2026-12-10T00:00:00Z"}],
        "pageNumber": 2, "pageSize": 10, "total": 16, "httpStatusCode": 200, "success": True,
    }), response({"apiKey": {"apiKeyID": "k", "ipBlacklist": []},
                  "ipBlacklist": [{"ipAddress": "192.0.2.1", "description": "example"}]}))
    pages = keys.list(page_number=2)
    item, = run(pages.next_items())
    assert item.last_modified_time == "2026-12-10T00:00:00Z"
    assert item.team_id is UNSET
    assert wire.calls[0][2] == {"pageNumber": 2}
    receipt = pages.last_metadata.envelope_fields
    assert receipt["httpStatusCode"] == 200 and receipt["success"] is True
    result = run(keys.update("k", name="example"))
    assert wire.calls[1] == ("UpdateApiKey", {"apiKeyID": "k"}, {}, {"apiKeyName": "example"})
    assert result.api_key.ip_blacklist == [] and result.api_metadata.envelope_fields["ipBlacklist"][0]["ipAddress"] == "192.0.2.1"


def test_quota_whole_gb_range_and_fractional_usage(session):
    quota, wire = session("Quota", response({"quota": {"tagValue": "t", "memoryGB": 2097152}}),
                          response({"quota": {"tagValue": "t"}, "usage": {"memoryGB": 0.1}}))
    result = run(quota.update(team_id="t", memory_size=2147483648, pause_concurrency=None))
    assert result.quota.memory_size == 2147483648
    assert wire.calls[0][3] == {"tagValue": "t", "memoryGB": 2097152, "pauseConcurrency": None}
    assert run(quota.get_info(team_id="t")).usage.memory_size == 102.4


@pytest.mark.parametrize("bad_id", ["", None])
def test_service_error_uses_valid_header_with_sparse_body_id(session, bad_id):
    service, _ = session("Team", (403, {"X-Acs-Request-Id": "actual-request"}, {"requestId": bad_id, "code": "Denied"}))
    with pytest.raises(CloudApiError) as caught:
        run(service.get_info("team"))
    assert (caught.value.code, caught.value.request_id) == ("Denied", "actual-request")


def test_missing_storage_endpoint_can_be_submitted(session):
    volume, wire = session("Volume", response({"volume": {"volumeID": "v"}}))
    assert run(volume.create("v", team_id="t", oss_volume_config={"bucket_name": "bucket"})).volume.volume_id == "v"
    assert wire.calls[0][3]["ossVolumeConfig"] == {"bucketName": "bucket"}


@pytest.mark.parametrize("operation", ["update", "reset", "delete"])
def test_key_mutation_honors_requested_team_when_preread_omits_scope(session, operation):
    keys, wire = session("ApiKey", (200, {"x-acs-request-id": "lookup-only"}, {"apiKey": {"apiKeyID": "key"}}))
    with pytest.raises(CloudResponseContractError) as failure:
        run(getattr(keys, operation)("key", team_id="team", **({"name": "next"} if operation == "update" else {})))
    assert failure.value.field_path == "$.apiKey.teamID" and failure.value.request_id == "lookup-only"
    assert wire.calls == [("DescribeApiKey", {"apiKeyID": "key"}, {}, UNSET)]


def test_snapshot_names_and_paginator_arguments(session):
    row = {"snapshotID": "snap", "teamID": "ours", "names": ["team/one:v2", "team/two:v2"]}
    snapshots, _ = session(
        "Snapshot", response({"snapshot": row}, 201),
        response({"snapshots": [row], "nextToken": "page-2"}),
        response({"snapshots": [{"snapshotID": "x"}, {"snapshotID": "y", "names": None},
                                {"snapshotID": "z", "names": []}]}))
    created = run(snapshots.create(team_id="ours", sandbox_id="source", name="short"))
    assert created.snapshot.names == row["names"]
    pages = snapshots.list(team_id="ours", sandbox_id="source", name="short", max_results=3)
    assert (pages.sandbox_id, pages.name, pages.limit) == ("source", "short", 3)
    assert run(pages.next_items())[0].names == row["names"]
    assert [item.names for item in run(pages.next_items())] == [UNSET, None, []]
    assert "next_token" not in pages.query and not pages.has_next


def test_volume_response_content_fields_are_separate_from_storage_credentials(session):
    rows = [{"volumeID": "v", "token": "content-value"},
            {"volumeID": "v", "token": None, "domain": ""},
            {"volumeID": "v", "token": "", "domain": None}, {"volumeID": "v"}]
    volume, _ = session("Volume", *(response({"volume": row}) for row in rows))
    created = run(volume.create("test", team_id="ours", oss_volume_config={"bucket_name": "bucket"}))
    assert created.volume.token == "content-value" and created.volume.domain is UNSET
    assert "content-value" not in repr(created.volume)
    for row in rows[1:]:
        result = run(volume.get_info("v", team_id="ours"))
        assert result.volume.token == row.get("token", UNSET) and result.volume.domain == row.get("domain", UNSET)


@pytest.mark.parametrize("family, rows", [("Team", "teams"), ("ApiKey", "apiKeys")])
def test_numbered_lists_read_numeric_cursors_and_keep_pager_filters(session, family, rows):
    def page(number):
        return response({rows: [], "pageNumber": number, "pageSize": 1, "total": 3})
    service, wire = session(family, page(2), page(3), page(1))
    pager = service.list(page_number=2, name="first", max_results=1)
    assert run(pager.next_items()) == [] and pager.next_token == "3"
    assert run(pager.next_items()) == [] and pager.next_token is None
    assert pager.query["page_number"] == 2 and pager.query["name"] == "first"
    assert run(service.list(next_token="1", name="other", max_results=1).next_items()) == []
    assert [req[2]["pageNumber"] for req in wire.calls] == [2, "3", "1"]
    with pytest.raises(ValueError, match="pageNumber"):
        run(service.list(page_number="2").next_items())
    with pytest.raises(ValueError, match="page_number and next_token"):
        run(service.list(next_token="2", page_number=2).next_items())
    assert len(wire.calls) == 3
    for number in (2**31, -2**31 - 1):
        service, wire = session(family, response({"Code": "InvalidPage"}, 400))
        with pytest.raises(CloudApiError) as error:
            run(service.list(next_token=str(number)).next_items())
        assert wire.calls[0][2]["pageNumber"] == str(number)
        assert error.value.request_id == "request"


def test_juicefs_accepts_sparse_requests_preserves_absence_and_masks_tokens(session):
    fields = [({}, {}), ({"token": ""}, {"token": ""}), ({"args": []}, {"args": []}),
              ({"name": "vol"}, {"volumeName": "vol"}), ({"remote_dir": ""}, {"remoteDir": ""}),
              ({"base_url": "https://juicefs.example"}, {"baseURL": "https://juicefs.example"})]
    reply = response({"volume": {"volumeID": "v", "teamID": "t"}})
    service, wire = session("Volume", *[reply for _ in range(2 * len(fields))])
    for config, expected in fields:
        created = run(service.create(name="v", team_id="t", juice_fs_volume_config=config))
        changed = run(service.update("v", team_id="t", juice_fs_volume_config=config))
        assert [call[3]["juiceFSVolumeConfig"] for call in wire.calls[-2:]] == [expected, expected]
        assert created.volume.juice_fs_volume_config is changed.volume.juice_fs_volume_config is UNSET
