"""Observable resource-model behavior against a controlled cloud transport."""

import asyncio
import inspect
from types import SimpleNamespace

import httpx
import pytest

from agent_sandbox_sdk import _models as models
from agent_sandbox_sdk._common import UNSET
from agent_sandbox_sdk._control import CloudApiError, CloudResponseContractError
from agent_sandbox_sdk._pagination import PaginationContractError
from agent_sandbox_sdk._recipe import TemplateBuilder
from agent_sandbox_sdk._resources import RESOURCE_CLASSES


class RecordingTransport:
    def __init__(self, *responses):
        self.responses = iter(responses)
        self.calls = []

    def request(self, action, **request):
        self.calls.append((action, request))
        response = next(self.responses)
        if isinstance(response, BaseException):
            raise response
        return response

    async def request_async(self, action, **request):
        return self.request(action, **request)


def client_with(*responses):
    transport = RecordingTransport(*responses)
    from agent_sandbox_sdk._connection_options import ConnectionOptions
    client = SimpleNamespace(_transport=transport, _connection_defaults=ConnectionOptions(),
                             _options=lambda timeout, headers: (timeout, headers or {}))
    for name, base in RESOURCE_CLASSES.items():
        setattr(client, name, type(name, (base,), {"_client": client}))
    return client, transport


def ok(body):
    return 200, {"x-acs-request-id": "request-1"}, body


def envelope(**fields):
    return {"code": "OK", "message": "ok", "requestId": "request-1", **fields}


def template_payload():
    return envelope(template={"templateId": "tpl", "teamId": "t", "name": "demo", "resourceTags": [], "qos": "default",
                              "status": {"state": "ready"}})


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_template_records_preserve_future_types_and_default_an_empty_type(asynchronous):
    def run(value):
        return asyncio.run(value) if asynchronous else value

    row = template_payload()["template"]
    layer = {**row, "templateId": "lib", "templateType": "layer"}
    del layer["qos"]
    invalid_types = (None, 123)
    client, _ = client_with(
        ok(template_payload()), ok(template_payload()), ok(template_payload()),
        ok(envelope(templates=[row, layer, {**row, "templateType": ""},
                               {**row, "templateType": "future", "status": {"state": "queued"}}], maxResults=4)),
        *(ok(envelope(template={**row, "templateType": value})) for value in invalid_types),
    )
    templates = client.AsyncTemplate if asynchronous else client.Template
    created = run(templates.create("demo", team_id="t", build_config={"image": "registry/demo"}))
    updated = run(templates.update("tpl", team_id="t", runtime_config={"memory_size": 2048}))
    detail = run(templates.get_info("tpl", team_id="t"))
    for result in (created, updated, detail):
        assert result.template.template_type == "default"
    items = run(templates.list(team_id="t").next_items())
    assert [item.template_type for item in items] == ["default", "layer", "default", "future"]
    assert items[-1].status.state == "queued"
    for _ in invalid_types:
        with pytest.raises(CloudResponseContractError):
            run(templates.get_info("tpl", team_id="t"))


def test_team_and_template_use_service_field_names_and_nesting():
    client, transport = client_with(ok(envelope(team={"name": "sales", "teamId": "id"})))
    result = client.Team.create(name="sales", qos="economy")
    action, request = transport.calls[0]
    assert (action, request["body"]) == ("CreateTeam", {"name": "sales", "qos": "economy"})
    assert request["path"] == request["query"] == {}
    assert isinstance(result.team, models.TeamInfo)
    assert result.team.name == "sales" and result.team.team_id == "id"
    assert result.team.description is UNSET
    with pytest.raises(TypeError):
        client.Team.create(team_name="sales")
    with pytest.raises(TypeError):
        client.Sandbox.create(template="base", team_id="id")
    with pytest.raises(TypeError):
        client.Team.list(limit=3)
    with pytest.raises(TypeError):
        client.Snapshot.delete("snapshot")
    assert len(transport.calls) == 1


def test_nested_properties_maps_and_false_values_use_their_real_wire_contract():
    client, transport = client_with(ok(envelope(volume={"volumeId": "vol"})))
    client.Volume.create("report", team_id="team", oss_volume_config={"bucket_name": "bucket", "bucket_path": "/folder", "endpoint": "oss.example"})
    assert transport.calls[0][1]["body"] == {
        "name": "report",
        "ossVolumeConfig": {"bucketName": "bucket", "bucketPath": "/folder", "endpoint": "oss.example"},
    }
    assert transport.calls[0][1]["path"] == {"teamId": "team"}
    with pytest.raises(TypeError, match="bucket_name"):
        client.Volume.create("report", team_id="team", oss_volume_config={"bucketName": "bucket"})


def test_api_key_omission_null_empty_and_empty_body_are_distinct():
    client, transport = client_with(*(ok(envelope(apiKey={"apiKeyId": "key"})) for _ in range(4)))
    client.ApiKey.update("key", team_id="t")
    client.ApiKey.update("key", team_id="t", allowed_vpcs=None)
    client.ApiKey.update("key", team_id="t", allowed_vpcs=[])
    client.ApiKey.update("key", team_id="t", empty_body=True)
    assert [req["body"] for _, req in transport.calls] == [UNSET, {"allowedVpcs": None}, {"allowedVpcs": []}, {}]
    with pytest.raises(ValueError):
        client.ApiKey.update("key", team_id="t", allowed_vpcs=None, empty_body=True)
    with pytest.raises(ValueError):
        client.ApiKey.update("key", team_id="t", name=None)
    assert len(transport.calls) == 4


def test_sandbox_source_and_update_contracts_are_checked_before_io():
    client, transport = client_with()
    for values in ({}, {"template_id": "t", "snapshot_id": "s"}):
        with pytest.raises(ValueError):
            client.Sandbox.create(team_id="t", **values)
    with pytest.raises(ValueError):
        client.Sandbox.update("s", team_id="t")
    with pytest.raises(ValueError):
        client.Sandbox.update("s", team_id="t", network={"allow_public_traffic": False})
    assert transport.calls == []


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_service_validates_business_values(asynchronous):
    client, transport = client_with(*[(400, {}, {"code": "Invalid", "requestId": "service-id"})] * 6)
    def call(resource, operation, *args, **fields):
        bound = getattr(client, ("Async" if asynchronous else "") + resource)
        result = getattr(bound, operation)(*args, **fields)
        return asyncio.run(result) if asynchronous else result

    for resource, operation, args, fields, expected in [
        ("Sandbox", "allocate_l4_endpoint", ["s"], {"internal_port": 49983}, {"internalPort": 49983}),
        ("ApiKey", "update", ["k"], {"ip_whitelist": [{"ip_address": "192.0.2.1"}],
                                      "ip_blacklist": [{"ip_address": "192.0.2.2"}]},
         {"ipWhitelist": [{"ipAddress": "192.0.2.1"}], "ipBlacklist": [{"ipAddress": "192.0.2.2"}]}),
        ("Quota", "update", [], {"cpu": -1}, {"cpu": -1}),
        ("Quota", "update", [], {"memory_size": -1}, {"memorySize": -1}),
        ("Quota", "update", [], {"cpu": -1, "memory_size": 512}, {"cpu": -1, "memorySize": 512}),
        ("Sandbox", "create", ["tpl"], {"auto_resume": True, "on_timeout": "pause_filesystem", "timeout": -1},
         {"templateId": "tpl", "autoResume": True, "onTimeout": "pause_filesystem", "timeout": -1}),
    ]:
        with pytest.raises(CloudApiError) as error:
            call(resource, operation, *args, team_id="t", **fields)
        assert error.value.request_id == "service-id"
        assert transport.calls[-1][1]["body"] == expected
    assert len(transport.calls) == 6

    client, transport = client_with(ok(envelope(quota={}, usage={})))
    call("Quota", "update", team_id="t", cpu=-1, memory_size=-1)
    assert transport.calls[0][1]["body"] == {"cpu": -1, "memorySize": -1}


def test_projection_preserves_wire_metadata_and_future_states():
    client, transport = client_with(ok({
        "requestId": "body-id", "code": "200", "message": "ok",
        "sandbox": {"sandboxId": "s", "teamId": "t", "state": "future", "onTimeout": "kill", "autoResume": False,
                    "cpu": 0.5, "metadata": {"USER_Setting": "1"}},
    }))
    info = client.Sandbox.update("s", team_id="t", idle_timeout=None)
    assert transport.calls[0][1]["body"] == {"idleTimeout": None}
    assert info.sandbox_id == "s" and info.state == "future" and info.cpu == .5 and info.auto_resume is False
    assert info.metadata == {"USER_Setting": "1"}
    assert info.api_metadata.request_id == "body-id"
    assert dict(info.api_metadata.envelope_fields) == {
        "requestId": "body-id", "code": "200", "message": "ok",
    }
    with pytest.raises(TypeError):
        info.api_metadata.envelope_fields["success"] = False


def test_strict_response_and_authorized_extensions():
    client, _ = client_with(
        ok({"code": "OK", "message": "ok", "requestId": "request-1",
            "sandbox": {"sandboxId": "s"}}),
        ok(envelope(team={"teamId": "real", "team_id": "untrusted", "newField": 4})),
        ok(None), ok(envelope()),
    )
    with pytest.raises(CloudResponseContractError) as err:
        client.Sandbox.get_info("s", team_id="t")
    assert err.value.field_path.startswith("$.sandbox.")
    assert err.value.request_id == "request-1"
    team = client.Team.get_info("t").team
    assert team.team_id == "real"
    assert team.extra_fields == {"team_id": "untrusted", "newField": 4}
    with pytest.raises(CloudResponseContractError):
        client.Template.delete("tpl", team_id="t")
    assert isinstance(client.Template.delete("tpl", team_id="t"), models.OperationSuccessResult)


@pytest.mark.parametrize("status,payload,path", [
    (201, envelope(), "$.snapshot"),
    (201, envelope(snapshot={}), "$.snapshot.snapshotId"),
    (202, envelope(snapshot={"snapshotId": "snap"}), "$.status"),
    (204, None, "$.status"),
])
def test_create_success_requires_resource_envelope(status, payload, path):
    client, transport = client_with((status, {"x-acs-request-id": "r"}, payload))
    with pytest.raises(CloudResponseContractError) as err:
        client.Snapshot.create(team_id="team", sandbox_id="sandbox")
    assert (err.value.status_code, err.value.field_path) == (status, path)
    assert len(transport.calls) == 1


def test_created_status_does_not_turn_a_read_or_acknowledgement_into_a_success():
    client, _ = client_with((201, {}, envelope(team={"teamId": "team"})), (201, {}, envelope()))
    for lookup in (lambda: client.Team.get_info("team"),
                   lambda: client.Sandbox.pause("sandbox", team_id="team")):
        with pytest.raises(CloudResponseContractError) as err:
            lookup()
        assert (err.value.status_code, err.value.field_path) == (201, "$.status")


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_pause_needs_its_business_receipt_even_if_a_header_has_a_request_id(use_async):
    client, transport = client_with(ok(None), ok({"code": "200", "message": "ok"}))
    bound = client.AsyncSandbox if use_async else client.Sandbox
    with pytest.raises(CloudResponseContractError) as caught:
        result = bound.pause("sandbox", team_id="team")
        if use_async:
            asyncio.run(result)
    assert caught.value.field_path == "$" and caught.value.request_id == "request-1"
    result = bound.pause("sandbox", team_id="team")
    assert (asyncio.run(result) if use_async else result).api_metadata.request_id == "request-1"
    assert len(transport.calls) == 2


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_team_page_defaults_only_its_missing_receipt_attributes(use_async):
    client, _ = client_with((200, {}, {"teams": []}), ok({"teams": []}),
                            ok({"teams": [], "code": "OK", "message": "", "requestId": "body-id"}),
                            ok({"teams": [], "requestId": ""}))
    teams = client.AsyncTeam if use_async else client.Team
    for expected in [(None, None, None), (None, None, "request-1"), ("OK", "", "body-id"), (None, None, "request-1")]:
        pager = teams.list()
        items = pager.next_items()
        assert (asyncio.run(items) if use_async else items) == []
        page = pager.last_result
        assert (page.code, page.message, page.request_id) == expected
        assert page.total is UNSET
        if expected[2] is None:
            assert page.api_metadata.request_id is UNSET


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_team_detail_uses_valid_request_id_from_same_response_header(use_async):
    client, _ = client_with(ok({"team": {"teamId": "t"}, "code": "OK", "message": ""}))
    teams = client.AsyncTeam if use_async else client.Team
    result = teams.get_info("t")
    detail = asyncio.run(result) if use_async else result
    assert detail.request_id == detail.api_metadata.request_id == "request-1"


def test_errors_preserve_service_details_and_missing_success_fields_are_rejected():
    client, _ = client_with((403, {"Set-Cookie": "sensitive", "X-Request-Id": "rid"},
                             {"Code": "Denied", "Message": "sensitive", "AccessDeniedDetail": {"scope": "team"}}),
                            ok({"code": "Denied"}), (403, {}, {"code": "Forbidden", "message": "denied", "requestId": "r2"}))
    with pytest.raises(CloudApiError) as err:
        client.Team.get_info("t")
    assert err.value.status_code == 403 and err.value.code == "Denied" and err.value.request_id == "rid"
    assert err.value.access_denied_detail == {"scope": "team"}
    assert "sensitive" not in str(err.value) and "Set-Cookie" not in err.value.headers
    with pytest.raises(CloudApiError):
        client.Team.get_info("t")
    with pytest.raises(CloudApiError):
        client.Sandbox.get_info("s", team_id="t")


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_page_headers_override_only_supplied_names_for_one_page(asynchronous):
    client, transport = client_with(
        ok({"snapshots": [], "nextToken": "second"}),
        ok({"snapshots": [], "nextToken": "third"}),
        ok({"snapshots": []}),
    )
    resource = client.AsyncSnapshot if asynchronous else client.Snapshot
    pages = resource.list(team_id="t", api_headers={"X-List": "keep", "X-Shared": "original"})
    for options in ({}, {"api_headers": {"x-shared": "override", "X-Page": "once"}}, {}):
        result = pages.next_items(**options)
        assert (asyncio.run(result) if asynchronous else result) == []
    actual = [{key.lower(): value for key, value in req["headers"].items()} for _, req in transport.calls]
    first = {"x-list": "keep", "x-shared": "original"}
    assert actual == [first, {**first, "x-shared": "override", "x-page": "once"}, first]
    assert not pages.has_next


def test_paging_is_lazy_preserves_filters_and_supports_failure_retry():
    client, transport = client_with(
        ok({"snapshots": [], "nextToken": "next"}), TimeoutError(),
        ok({"snapshots": [{"snapshotId": "snap"}]}),
    )
    tags = [{"tag_key": "app", "tag_value": "one"}]
    pager = client.Snapshot.list(team_id="t", resource_tags=tags, max_results=2)
    tags[0]["tag_value"] = "two"
    assert pager.has_next and transport.calls == []
    assert pager.next_items() == [] and pager.next_token == "next"
    assert pager.last_result.request_id == pager.last_metadata.request_id
    with pytest.raises(TimeoutError):
        pager.next_items()
    page = pager.next_items(request_timeout=1.2, api_headers={"x-extra": "v"})
    assert [snap.snapshot_id for snap in page] == ["snap"]
    assert not pager.has_next and pager.next_token is None
    assert [req["query"].get("nextToken") for _, req in transport.calls] == [None, "next", "next"]
    assert transport.calls[-1][1]["query"]["resourceTags"] == [{"tagKey": "app", "tagValue": "one"}]
    assert transport.calls[-1][1]["request_timeout"] == 1.2


def test_invalid_or_repeated_cursor_keeps_real_last_page():
    client, _ = client_with(ok({"snapshots": [], "nextToken": "already"}), ok({"nextToken": "more"}))
    page = client.Snapshot.list(team_id="t", next_token="already")
    with pytest.raises(PaginationContractError) as err:
        page.next_items()
    assert not page.has_next and err.value.last_result is page.last_result
    page = client.Team.list()
    with pytest.raises(PaginationContractError):
        page.next_items()
    assert page.last_result.next_token == "more"


def test_async_cursor_pages_preserve_type_and_wait_for_read():
    client, transport = client_with(
        ok({"teams": [{"name": "one"}], "nextToken": "next", "maxResults": 1}),
        ok({"teams": [{"name": "two"}], "maxResults": 1}),
    )
    async def read():
        pager = client.AsyncTeam.list(max_results=1)
        assert not inspect.isawaitable(pager)
        assert transport.calls == []
        rows = []
        while pager.has_next:
            rows.extend(await pager.next_items())
        return rows
    assert [team.name for team in asyncio.run(read())] == ["one", "two"]
    assert transport.calls[-1][1]["query"] == {"maxResults": 1, "nextToken": "next"}


def test_template_null_sparse_and_build_contract():
    client, tr = client_with(ok(template_payload()))
    client.Template.update("tpl", team_id="t", runtime_config={"allowed_vpcs": []}, build_config=None)
    assert tr.calls[0][1]["body"] == {"runtimeConfig": {"allowedVpcs": []}, "buildConfig": None}
    client, tr = client_with(ok(template_payload()))
    config = {"image": "x", "steps": [{"type": "COPY", "args": []}]}
    client.Template.create("tpl", team_id="t", build_config=config)
    assert tr.calls[-1][1]["body"]["buildConfig"] == config


def test_allof_template_and_sandbox_vpc_fields_follow_new_wire_names():
    client, tr = client_with(ok(template_payload()), ok(template_payload()), (403, {}, {"Code": "Denied"}))
    vpc = {"vpc_id": "vpc", "v_switch_ids": ["vs"], "security_group_id": "sg"}
    client.Template.create("demo", team_id="t", build_config={"image": "example.test/base"},
                           runtime_config={"egress_vpc_config": vpc})
    client.Template.update("tpl", team_id="t", runtime_config={"egress_vpc_config": vpc},
                           build_config={"registry_config": {"cert_config": {"insecure": None}}})
    assert tr.calls[-1][1]["body"]["buildConfig"] == {"registryConfig": {"certConfig": {"insecure": None}}}
    for _, request in tr.calls:
        assert request["body"]["runtimeConfig"]["egressVpcConfig"] == {
            "vpcId": "vpc", "vSwitchIds": ["vs"], "securityGroupId": "sg",
        }
    with pytest.raises(CloudApiError):
        client.Sandbox.create(template_id="tpl", team_id="t", egress_vpc_config=vpc, timeout=0,
                              env_vars={"MixedCase_UserKey": "value"})
    assert tr.calls[-1][1]["body"] == {
        "templateId": "tpl", "timeout": 0, "envVars": {"MixedCase_UserKey": "value"},
        "egressVpcConfig": {"vpcId": "vpc", "vSwitchIds": ["vs"], "securityGroupId": "sg"},
    }


def test_layer_builder_and_step_options_are_submitted_unchanged():
    client, tr = client_with(ok(template_payload()), ok(template_payload()))
    recipe = TemplateBuilder().from_image("image")
    client.Template.create("layer", team_id="t", template_type="layer", build_config=recipe)
    config = {"image": "image", "steps": [{"type": "RUN", "args": ["true"]}]}
    client.Template.create("layer", team_id="t", template_type="layer", build_config=config)
    assert [request["body"] for _, request in tr.calls] == [
        {"name": "layer", "templateType": "layer", "buildConfig": item}
        for item in ({"image": "image"}, config)
    ]


def test_service_error_http_status_is_preserved():
    client, _ = client_with((409, {}, {"code": "Conflict", "message": "busy", "requestId": "r"}))
    with pytest.raises(CloudApiError) as err:
        client.Sandbox.pause("s", team_id="t")
    assert err.value.status_code == 409 and err.value.code == "Conflict"


def test_input_reset_does_not_make_a_required_numeric_response_nullable():
    client, tr = client_with(ok(envelope(quota={}, usage={})), ok(envelope(quota={"scalingCpuPerMinute": None}, usage={})))
    client.Quota.update(team_id="t", scaling_cpu_per_minute=None, instance_count=0)
    assert tr.calls[0][1]["body"] == {"scalingCpuPerMinute": None, "instanceCount": 0}
    with pytest.raises(CloudResponseContractError):
        client.Quota.get_info(team_id="t")


def test_control_transport_error_keeps_cause_while_async_cancel_propagates():
    original = httpx.ReadTimeout("sensitive transport detail")
    client, _ = client_with(original, httpx.ConnectError("sensitive detail"), asyncio.CancelledError())
    with pytest.raises(CloudApiError) as err:
        client.Team.get_info("t")
    assert err.value.cause is original and err.value.status_code is UNSET
    assert "sensitive" not in str(err.value)
    with pytest.raises(CloudApiError) as err:
        asyncio.run(client.AsyncTeam.get_info("t"))
    assert isinstance(err.value.cause, httpx.ConnectError)
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(client.AsyncTeam.get_info("t"))


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_instance_detail_extensions_and_confirmed_id_on_invalid_create(use_async):
    base = {"sandboxId": "instance", "teamId": "team", "state": "running", "onTimeout": "kill", "autoResume": False}
    rules = {"service.test": [{"transform": {"headers": {"X-Case": "value"}}}]}
    extended = {**base, "alias": None, "clientID": "client", "accountID": "account", "userID": "user",
                "envdVersion": "0.6.1", "envdAccessToken": "instance-test", "memoryMB": 1024, "diskSizeMB": 2048,
                "sandboxIdleTimeoutInSeconds": 0, "network": {"rules": rules},
                "volumeMounts": [{"name": "vol", "path": "/mnt/vol"}]}
    responses = [ok(envelope(sandbox=extended)), ok(envelope(sandbox=base)),
                 ok(envelope(sandbox={**base, "teamId": "different-team"}))]
    cloud, transport = client_with(*responses)
    service = cloud.AsyncSandbox if use_async else cloud.Sandbox

    def run(value):
        return asyncio.run(value) if use_async else value

    info = run(service.get_info("instance", team_id="team"))
    assert (info.alias, info.client_id, info.account_id, info.user_id) == (None, "client", "account", "user")
    assert info.envd_version == "0.6.1" and info.envd_access_token == "instance-test"
    assert (info.memory_mb, info.disk_size_mb, info.sandbox_idle_timeout_in_seconds) == (1024, 2048, 0)
    assert info.network.rules == rules and info.volume_mounts[0].path == "/mnt/vol"
    for expected in ("instance", None):
        with pytest.raises(CloudResponseContractError) as exc:
            run(service.create("tpl", team_id="team"))
        assert exc.value.request_id == "request-1" and getattr(exc.value, "sandbox_id", None) == expected
    assert [action for action, _ in transport.calls] == ["GetSandbox", "CreateSandbox", "CreateSandbox"]


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_name_filter_resolves_exactly_once_and_preserves_the_instance_cursor(asynchronous):
    template = template_payload()["template"]
    def templates(*rows, **cursor):
        return ok(envelope(templates=list(rows), maxResults=1, **cursor))
    client, wire = client_with(
        templates({**template, "name": "demo-extra"}, nextToken="template-page-2"),
        templates(template), (503, {}, {"message": "later"}), ok(envelope(sandboxes=[], maxResults=1, nextToken="next")),
        ok(envelope(sandboxes=[], maxResults=1)),
        templates(template, {**template, "templateId": "different"}), templates({**template, "name": "Demo"}),
        ok({"snapshots": [], "maxResults": 7}))
    resource = client.AsyncSandbox if asynchronous else client.Sandbox
    snapshot = client.AsyncSnapshot if asynchronous else client.Snapshot
    def take(pages):
        result = pages.next_items()
        return asyncio.run(result) if asynchronous else result

    states = ["running"]
    tags = [{"tag_key": "example", "tag_value": ""}]
    pages = resource.list(team_id="t", template_name="demo", max_results=1, state=states, resource_tags=tags)
    states.clear()
    pages.query["resource_tags"].clear()
    assert pages.query["state"] == ["running"] and pages.limit == 1 and not wire.calls
    with pytest.raises(CloudApiError) as retry:
        take(pages)
    assert retry.value.status_code == 503
    assert take(pages) == [] and pages.has_next and take(pages) == []
    assert [action for action, _ in wire.calls] == ["ListTemplates"] * 2 + ["ListSandboxes"] * 3
    for _, request in wire.calls[2:]:
        assert request["query"]["templateId"] == "tpl" and "templateName" not in request["query"]
        assert request["query"]["state"] == ["running"]
        assert request["query"]["resourceTags"] == [{"tagKey": "example", "tagValue": ""}]
    assert wire.calls[-1][1]["query"]["nextToken"] == "next"
    assert "next_token" not in pages.query and wire.calls[1][1]["query"]["nextToken"] == "template-page-2"
    assert pages.last_metadata.request_id == "request-1"
    with pytest.raises(ValueError, match="multiple"):
        take(resource.list(team_id="t", template_name="demo"))
    with pytest.raises(ValueError, match="did not match"):
        take(resource.list(team_id="t", template_name="demo"))
    with pytest.raises(ValueError, match="only one"):
        resource.list(team_id="t", template_name="demo", template_id="tpl")
    snap_pages = snapshot.list(team_id="t", sandbox_id="source", name="backup", max_results=7)
    assert take(snap_pages) == [] and (snap_pages.sandbox_id, snap_pages.name, snap_pages.limit) == ("source", "backup", 7)


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_named_cursor_resumes_the_same_template_and_rejects_a_different_query(asynchronous):
    row = template_payload()["template"]
    cloud, wire = client_with(ok(envelope(templates=[row], maxResults=1)),
                              ok(envelope(sandboxes=[], maxResults=1, nextToken="service-cursor")),
                              ok(template_payload()), ok(envelope(sandboxes=[], maxResults=1)))
    resource = cloud.AsyncSandbox if asynchronous else cloud.Sandbox
    def read(p):
        result = p.next_items()
        return asyncio.run(result) if asynchronous else result
    pages = resource.list(team_id="t", template_name="demo", max_results=1)
    assert read(pages) == []
    token = pages.next_token
    assert token.startswith("asbx-name-v1.")
    for bad in ({"team_id": "another", "template_name": "demo"}, {"team_id": "t", "template_name": "else"}):
        with pytest.raises(ValueError, match="does not match"):
            read(resource.list(**bad, next_token=token))
    resumed = resource.list(team_id="t", template_name="demo", max_results=1, next_token=token)
    assert read(resumed) == [] and not resumed.has_next
    assert [a for a, _ in wire.calls] == ["ListTemplates", "ListSandboxes", "GetTemplate", "ListSandboxes"]
    assert wire.calls[-2][1]["path"] == {"teamId": "t", "templateId": "tpl"}
    assert wire.calls[-1][1]["query"] == {"templateId": "tpl", "nextToken": "service-cursor", "maxResults": 1}


def test_layer_registry_auth_distinguishes_empty_and_complete_credentials():
    client, tr = client_with(ok(template_payload()), ok(template_payload()))
    for auth in ({}, {"user_name": "builder", "password": "fixture"}):
        client.Template.create("demo", team_id="t", template_type="layer", runtime_config=None,
                               build_config={"image": "custom", "registry_config": {"auth_config": auth}})
        request = tr.calls[-1][1]["body"]
        assert request["runtimeConfig"] is None
        assert request["buildConfig"]["registryConfig"]["authConfig"] == (
            {"userName": "builder", "password": "fixture"} if auth else {}
        )
