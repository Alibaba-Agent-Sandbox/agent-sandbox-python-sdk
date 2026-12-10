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


@pytest.mark.parametrize("total,count", [(0, 1), (1, 0), (5, 1), (21, 19)])
def test_numbered_paginator_rejects_contradictory_totals(session, total, count):
    service, _ = session("Team", response({"teams": [{"teamID": str(i)} for i in range(count)],
                                         "pageNumber": 1, "pageSize": 20, "total": total}))
    with pytest.raises(CloudResponseContractError, match="pagination"):
        run(service.list().next_items())


@pytest.mark.parametrize("total", [10_000, 10_001])
@pytest.mark.parametrize("family", ["Team", "ApiKey"])
def test_page_number_limit_keeps_last_results_and_never_returns_an_unusable_cursor(session, family, total):
    args = {"max_results": 1}
    if family == "Team":
        def page(number):
            return team_page(number, total, "last")
    else:
        args["team_id"] = "t"

        def page(number):
            return response({"apiKeys": [{"apiKeyID": "last", "teamID": "t"}],
                             "pageNumber": number, "pageSize": 1, "total": total})

    service, wire = session(family, page(1), page(9999), page(10_000))
    first = service.list(**args)
    assert len(run(first.next_items())) == 1
    # Start at the boundary without fetching 9,998 unrelated fixture pages.
    prefix = first.next_token.rsplit(".", 1)[0]
    pages = service.list(**args, next_token=f"{prefix}.9999")
    assert len(run(pages.next_items())) == 1
    assert pages.next_token == f"{prefix}.10000"
    if total == 10_000:
        assert len(run(pages.next_items())) == 1
    else:
        with pytest.raises(PaginationContractError, match="10000") as error:
            run(pages.next_items())
        assert error.value.last_result is pages.last_result
        returned = pages.last_result.teams if family == "Team" else pages.last_result.api_keys
        assert len(returned) == 1
    assert not pages.has_next and pages.next_token is None
    assert pages.last_result.next_token is UNSET
    assert pages.last_metadata.envelope_fields["total"] == total
    assert [c[2]["pageNumber"] for c in wire.calls] == [1, 9999, 10_000]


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
    assert run(teams.get_info("t")).request_id == ""


def test_delete_keeps_a_header_only_acknowledgement_empty(session):
    snapshots, _ = session("Snapshot", response({}))
    deleted = run(snapshots.delete("snap", team_id="t"))
    assert deleted == {} and deleted.get("request_id") is None
    assert (deleted.code, deleted.message, deleted.request_id) == (None, None, "request")


def test_qos_uses_only_a_literal_the_service_reported(session):
    teams, _ = session("Team", response({"team": {"teamID": "t", "plan": "performance"}}))
    assert run(teams.get_info("t")).team.qos == "performance"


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
            "internetAccess": False, "vpcConfig": {"vpcId": "egress-vpc"},
            "sandboxConfig": {"generation": 2, "image": "registry/base", "registryConfig": {
                "authConfig": {"userName": "reader", "password": "test-secret"}, "networkConfig": {"vpcId": "image-vpc"}}}}})
    assert (result.template.template_id, result.template.name, result.template.resource_tags) == ("tpl", UNSET, UNSET)
    assert (result.code, result.message, result.request_id) == (None, None, "request")
    item = run(templates.get_info("tpl", team_id="team")).template
    assert (item.team_id, item.runtime_config.cpu, item.runtime_config.allowed_vpcs) == ("team", 4, ["vp-1"])
    assert item.runtime_config.egress_vpc_config.vpc_id == "egress-vpc"
    assert item.build_config.network_config.vpc_id == "image-vpc"
    assert item.build_config.extra_fields == {} and item.build_config.network_config.extra_fields == {}
    assert (item.qos, item.resource_tags) == (UNSET, UNSET)
    assert len(wire.calls) == 2


def test_template_pagination_returns_one_service_page_and_keeps_real_resume_token(session):
    pages, wire = session("Template",
        response({"templates": [native_template("one", 1), native_template("two")], "nextToken": "p+1"}),
        response({"templates": [native_template("old", 1)], "maxResults": 1, "nextToken": "p/2"}),
        response({"templates": [native_template("layer", 1, templateType="layer")], "nextToken": "p3"}),
        response({"templates": [native_template("three")] }))
    listing = pages.list(team_id="team", max_results=2, resource_tags=[{"tag_key": "p"}])
    assert [(item.template_id, item.template_type) for item in run(listing.next_items())] == [
        ("two", "default")]
    assert listing.next_token == "p+1"
    page = listing.last_result
    assert (page.code, page.message, page.request_id) == (None, None, "request")
    assert page.max_results == 2
    assert run(listing.next_items()) == []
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
    (native_template(generation=1), "delete", PreviewUnsupportedError),
    (native_template(runtimeConfig={}), "update", PreviewUnsupportedError),
    (native_template(templateType="layer"), "update", PreviewUnsupportedError),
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
    for options in ({"runtime_config": {"allowed_vpcs": None}}, {"build_config": {"steps": None}},
                    {"runtime_config": None}, {"qos": "default"}, {"qos": None}):
        with pytest.raises(PreviewUnsupportedError):
            run(templates.update("tpl", team_id="team", **options))
    with pytest.raises(PreviewUnsupportedError):
        run(templates.create("test", team_id="team", build_config={"image": "base"}, client_token="retry"))
    assert wire.calls == []


def test_layer_create_uses_image_registry_and_build_network_without_ordinary_generation(session):
    templates, wire = session("Template", response({"templateID": "layer1"}))
    item = run(templates.create("lib", team_id="team", template_type="layer", qos=None,
                               runtime_config=None, build_config={"image": "r/lib"})).template
    assert item.template_id == "layer1"
    assert wire.calls[0][3] == {"name": "lib", "teamID": "team", "templateType": "layer",
                                "runtimeConfig": {"sandboxConfig": {"image": "r/lib"}}}


@pytest.mark.parametrize("response_body", [{}, {"templateID": ""}, {"templateID": "wrong"}])
def test_template_write_requires_returned_identity(session, response_body):
    templates, wire = session("Template", response(native_template()), response(response_body))
    with pytest.raises(CloudResponseContractError, match="templateID"):
        run(templates.update("tpl", team_id="team", runtime_config={"cpu": 2}))
    assert [name for name, *_ in wire.calls] == ["GetTemplate", "UpdateTemplate"]


def test_native_team_plan_is_typed_and_preserved_on_page_changes(session):
    reply = response({"team": {"teamID": "t", "plan": "ent"}})
    team, wire = session("Team", reply, reply, team_page(1, 2, "one"), team_page(2, 2, "two"))
    assert run(team.create(name="name", plan="ent")).team.plan == "ent"
    assert run(team.update("t", plan="ent")).team.plan == "ent"
    pages = team.list(plan="pro", max_results=1)
    assert run(pages.next_items())[0].plan == "pro"
    with pytest.raises(PreviewUnsupportedError):
        run(team.list(plan="std", max_results=1, next_token=pages.next_token).next_items())
    assert run(pages.next_items())[0].name == "two"
    assert wire.calls[0][3] == {"teamName": "name", "plan": "ent"}
    assert wire.calls[1][3] == {"plan": "ent"}
    assert [c[2] for c in wire.calls[2:]] == [
        {"plan": "pro", "pageSize": 1, "pageNumber": n} for n in (1, 2)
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
    run(templates.update("tpl", team_id="team", plan="std", build_config={**build, "os_type": "linux-amd64"}))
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
    assert not hasattr(result, "copy") and not hasattr(result, "registry_config")


def test_empty_copy_and_source_registry_preconditions(session):
    templates, wire = session("Template")
    with pytest.raises(ValueError):
        run(templates.create("demo", team_id="team", build_config={"image": "img", "copy": {}}))
    with pytest.raises(ValueError):
        run(templates.update("tpl", team_id="team", build_config={"copy": {}}))
    with pytest.raises(ValueError, match="acr_instance_id"):
        run(templates.create("demo", team_id="team", build_config={"image": "img", "registry_type": "acree"}))
    assert wire.calls == []


def test_current_native_model_fields_survive_projection(session):
    keys, _ = session("ApiKey", response({"apiKey": {"apiKeyID": "k", "teamID": "t", "teamPlan": "pro"}}))
    assert run(keys.get_info("k", team_id="t")).api_key.team_plan == "pro"
    volumes, _ = session("Volume", response({"volume": {"volumeID": "v", "teamID": "t", "userID": "owner"}}))
    assert run(volumes.get_info("v", team_id="t")).volume.user_id == "owner"


def test_current_quota_integer_width_is_checked_before_submit(session):
    quota, wire = session("Quota")
    with pytest.raises(ValueError):
        run(quota.update(team_id="t", cpu=float(2**32)))
    assert wire.calls == []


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
