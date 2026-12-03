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
from e2b import InvalidArgumentException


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
    client = SimpleNamespace(_transport=transport, _options=lambda timeout, headers: (timeout, headers or {}))
    for name, base in RESOURCE_CLASSES.items():
        setattr(client, name, type(name, (base,), {"_client": client}))
    return client, transport


def ok(body):
    return 200, {"x-acs-request-id": "request-1"}, body


@pytest.mark.parametrize("resource,member,identity,arguments", [
    ("Volume", "volume", "volumeID", {"volume_name": "work", "team_id": "team"}),
    ("Snapshot", "snapshot", "snapshotID", {"team_id": "team", "sandbox_id": "s"}),
])
@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_created_resource_requires_a_usable_identity(resource, member, identity, arguments, asynchronous):
    def call(payload):
        client, _ = client_with((201, {}, payload))
        group = getattr(client, ("Async" if asynchronous else "") + resource)
        pending = group.create(**arguments)
        return asyncio.run(pending) if asynchronous else pending

    envelope = {"code": "200", "httpStatusCode": 201, "success": True, member: {identity: "new-id"}}
    result = call(envelope)
    assert result.api_metadata.status_code == 201
    assert getattr(getattr(result, member), member + "_id") == "new-id"
    for invalid in ({}, {member: {}}, {member: {identity: "   "}}, {member: {identity: 1}}):
        with pytest.raises(CloudResponseContractError):
            call(invalid)
    for refusal in ({"success": False}, {"code": "InvalidParameter"}, {"httpStatusCode": 403}):
        with pytest.raises(CloudApiError) as error:
            call({**envelope, **refusal})
        assert type(error.value) is CloudApiError


def test_team_and_template_use_service_field_names_and_nesting():
    client, transport = client_with(ok({"code": "200", "team": {"teamName": "sales", "teamID": "id"}}))
    result = client.Team.create(team_name="sales", plan="eco")
    action, request = transport.calls[0]
    assert (action, request["body"]) == ("CreateTeam", {"teamName": "sales", "plan": "eco"})
    assert request["path"] == request["query"] == {}
    assert isinstance(result.team, models.TeamInfo)
    assert result.team.team_name == "sales" and result.team.team_id == "id"
    assert result.team.description is UNSET
    with pytest.raises(TypeError):
        client.Team.create(name="sales")
    with pytest.raises(TypeError):
        client.Sandbox.create(template="base", team_id="id")
    with pytest.raises(TypeError):
        client.Team.list(limit=3)
    with pytest.raises(TypeError):
        client.Snapshot.delete("snapshot")
    assert len(transport.calls) == 1


def test_nested_properties_maps_and_false_values_use_their_real_wire_contract():
    client, transport = client_with(ok({}))
    client.Volume.create("report", team_id="team", oss_volume_config={"bucket_name": "bucket", "bucket_path": "/folder"})
    assert transport.calls[0][1]["body"] == {
        "volumeName": "report", "teamID": "team",
        "ossVolumeConfig": {"bucketName": "bucket", "bucketPath": "/folder"},
    }
    with pytest.raises(TypeError, match="bucket_name"):
        client.Volume.create("report", oss_volume_config={"bucketName": "bucket"})


def test_api_key_omission_null_empty_and_empty_body_are_distinct():
    client, transport = client_with(*(ok({}) for _ in range(4)))
    client.ApiKey.update("key")
    client.ApiKey.update("key", vpc_bindings=None)
    client.ApiKey.update("key", vpc_bindings=[])
    client.ApiKey.update("key", empty_body=True)
    assert [req["body"] for _, req in transport.calls] == [UNSET, {"vpcBindings": None}, {"vpcBindings": []}, {}]
    with pytest.raises(ValueError):
        client.ApiKey.update("key", vpc_bindings=None, empty_body=True)
    with pytest.raises(ValueError):
        client.ApiKey.update("key", api_key_name=None)
    assert len(transport.calls) == 4


def test_sandbox_source_and_update_contracts_are_checked_before_io():
    client, transport = client_with()
    for values in ({}, {"template_id": "t", "snapshot_id": "s"}, {"template_id": "t", "timeout": -1},
                   {"template_id": "t", "auto_resume": True, "on_timeout": "pause_filesystem"}):
        with pytest.raises(ValueError):
            client.Sandbox.create(team_id="t", **values)
    with pytest.raises(ValueError):
        client.Sandbox.update("s", team_id="t")
    with pytest.raises(ValueError):
        client.Sandbox.update("s", team_id="t", network={"allow_public_traffic": False})
    assert transport.calls == []


def test_projection_preserves_wire_metadata_and_future_states():
    client, transport = client_with(ok({
        "success": True, "requestId": "body-id", "code": "200", "message": "ok", "httpStatusCode": 200,
        "sandbox": {"sandboxID": "s", "teamID": "t", "state": "future", "onTimeout": "kill", "autoResume": False,
                    "cpu": 0.5, "metadata": {"USER_Setting": "1"}},
    }))
    info = client.Sandbox.update("s", team_id="t", idle_timeout=None)
    assert transport.calls[0][1]["body"] == {"idleTimeout": None}
    assert info.sandbox_id == "s" and info.state == "future" and info.cpu == .5 and info.auto_resume is False
    assert info.metadata == {"USER_Setting": "1"}
    assert info.api_metadata.request_id == "body-id"
    assert dict(info.api_metadata.envelope_fields) == {
        "success": True, "requestId": "body-id", "code": "200", "message": "ok", "httpStatusCode": 200,
    }
    with pytest.raises(TypeError):
        info.api_metadata.envelope_fields["success"] = False


def test_strict_response_and_authorized_extensions():
    client, _ = client_with(
        ok({"success": True, "code": "200", "message": "ok", "httpStatusCode": 200, "requestId": "request-1",
            "sandbox": {"sandboxID": "s"}}),
        ok({"team": {"teamID": "real", "team_id": "untrusted", "newField": 4}}),
        (202, {}, {"code": "200", "message": "accepted", "requestId": "202-result"}),
        ok(None), ok(UNSET),
    )
    with pytest.raises(CloudResponseContractError) as err:
        client.Sandbox.get_info("s", team_id="t")
    assert err.value.field_path.startswith("$.sandbox.")
    assert err.value.request_id == "request-1"
    team = client.Team.get_info("t").team
    assert team.team_id == "real"
    assert team.extra_fields == {"team_id": "untrusted", "newField": 4}
    accepted = client.WarmPool.delete("tpl", team_id="t")
    assert accepted.api_metadata.status_code == 202 and accepted.request_id == "202-result"
    with pytest.raises(CloudResponseContractError):
        client.Template.delete("tpl", team_id="t")
    assert isinstance(client.Template.delete("tpl", team_id="t"), models.EmptyOperationResult)


def test_disabled_or_nonsuccessful_business_response_prevents_success():
    client, _ = client_with((403, {"Set-Cookie": "sensitive", "X-Request-Id": "rid"},
                             {"Code": "Denied", "Message": "sensitive", "AccessDeniedDetail": {"scope": "team"}}),
                            ok({"code": "Denied"}), ok({"success": False, "code": "Forbidden"}))
    with pytest.raises(CloudApiError) as err:
        client.Team.get_info("t")
    assert err.value.status_code == 403 and err.value.code == "Denied" and err.value.request_id == "rid"
    assert err.value.access_denied_detail == {"scope": "team"}
    assert "sensitive" not in str(err.value) and "Set-Cookie" not in err.value.headers
    with pytest.raises(CloudApiError):
        client.Team.get_info("t")
    with pytest.raises(CloudApiError):
        client.Sandbox.get_info("s", team_id="t")


def test_certificate_material_and_private_repr():
    config = {"cert_name": "cert", "certificate": "PEM CERT", "private_key": "PEM SECRET"}
    client, transport = client_with(ok({"domainName": "example.test", "certConfig": {"certName": "cert"}}))
    info = client.CustomDomain.update("example.test", cert_config=config)
    assert transport.calls[0][1]["body"]["certConfig"] == {"certName": "cert", "certificate": "PEM CERT", "privateKey": "PEM SECRET"}
    assert info.cert_config.cert_name == "cert" and info.cert_config.private_key is UNSET
    assert "PEM" not in repr(info)


def test_paging_is_lazy_preserves_filters_and_supports_failure_retry():
    client, transport = client_with(
        ok({"snapshots": [], "nextToken": "next"}), TimeoutError(),
        ok({"snapshots": [{"snapshotID": "snap"}]}),
    )
    tags = [{"key": "app", "value": "one"}]
    pager = client.Snapshot.list(team_id="t", resource_tags=tags, max_results=2)
    tags[0]["value"] = "two"
    assert pager.has_next and transport.calls == []
    assert pager.next_items() == [] and pager.next_token == "next"
    with pytest.raises(TimeoutError):
        pager.next_items()
    page = pager.next_items(request_timeout=1.2, api_headers={"x-extra": "v"})
    assert [snap.snapshot_id for snap in page] == ["snap"]
    assert not pager.has_next and pager.next_token is None
    assert [req["query"].get("nextToken") for _, req in transport.calls] == [None, "next", "next"]
    assert transport.calls[-1][1]["query"]["resourceTags"] == [{"key": "app", "value": "one"}]
    assert transport.calls[-1][1]["request_timeout"] == 1.2


def test_invalid_or_repeated_cursor_keeps_real_last_page():
    client, _ = client_with(ok({"snapshots": [], "nextToken": "already"}), ok({"hasMore": True}))
    page = client.Snapshot.list(next_token="already")
    with pytest.raises(PaginationContractError) as err:
        page.next_items()
    assert not page.has_next and err.value.last_result is page.last_result
    page = client.CustomDomain.list()
    with pytest.raises(PaginationContractError):
        page.next_items()
    assert page.last_result.has_more is True


def test_async_numbered_pages_preserve_type_and_wait_for_read():
    client, transport = client_with(
        ok({"teams": [{"teamName": "one"}], "pageNumber": 1, "pageSize": 1, "total": 2}),
        ok({"teams": [{"teamName": "two"}], "pageNumber": 2, "pageSize": 1, "total": 2}),
    )
    async def read():
        pager = client.AsyncTeam.list(page_size=1)
        assert not inspect.isawaitable(pager)
        assert transport.calls == []
        rows = []
        while pager.has_next:
            rows.extend(await pager.next_items())
        return rows
    assert [team.team_name for team in asyncio.run(read())] == ["one", "two"]
    assert transport.calls[-1][1]["query"] == {"pageSize": 1, "pageNumber": 2}


def test_template_null_sparse_and_build_contract():
    client, tr = client_with(ok({}))
    client.Template.update("tpl", team_id="t", runtime_config={"ingress_vpc_bindings": []}, build_config=None)
    assert tr.calls[0][1]["body"] == {"runtimeConfig": {"ingressVpcBindings": []}, "buildConfig": None}
    with pytest.raises(ValueError):
        client.Template.create("tpl", team_id="t", build_config={"image": "x", "steps": [{"type": "COPY", "args": []}]})
    assert len(tr.calls) == 1


def test_allof_template_vpc_and_sandbox_vpc_use_distinct_pop_spellings():
    template = {"name": "demo", "templateID": "tpl", "teamID": "t", "resourceTags": [],
                "status": {"state": "ready"}, "plan": "eco"}
    client, tr = client_with(ok(template), ok({}), (403, {}, {"Code": "Denied"}))
    vpc = {"vpc_id": "vpc", "v_switch_ids": ["vs"], "security_group_id": "sg"}
    client.Template.create("demo", team_id="t", build_config={"image": "example.test/base"},
                           runtime_config={"egress_vpc_config": vpc})
    client.Template.update("tpl", team_id="t", runtime_config={"egress_vpc_config": vpc})
    for _, request in tr.calls:
        assert request["body"]["runtimeConfig"]["egressVpcConfig"] == {
            "vpcId": "vpc", "vSwitchIds": ["vs"], "securityGroupId": "sg",
        }
    with pytest.raises(CloudApiError):
        client.Sandbox.create(template_id="tpl", team_id="t", egress_vpc_config=vpc, timeout=0,
                              env_vars={"MixedCase_UserKey": "value"})
    assert tr.calls[-1][1]["body"] == {
        "templateID": "tpl", "timeout": 0, "envVars": {"MixedCase_UserKey": "value"},
        "egressVpcConfig": {"vpcID": "vpc", "vSwitchIDs": ["vs"], "securityGroupID": "sg"},
    }


def test_layer_builder_and_conditional_config_require_supported_inputs():
    client, tr = client_with()
    recipe = TemplateBuilder().from_image("image")
    with pytest.raises(InvalidArgumentException):
        client.Template.create("layer", team_id="t", template_type="layer", build_config=recipe)
    with pytest.raises(ValueError):
        client.Template.create("layer", team_id="t", template_type="layer",
                               build_config={"image": "image", "steps": [{"type": "RUN", "args": ["true"]}]})
    assert tr.calls == []


def test_business_http_status_is_honored_only_in_its_declared_envelope():
    client, _ = client_with(ok({"success": True, "code": "InvalidParameter", "message": "no",
                                "requestId": "r", "httpStatusCode": 400}), ok({"team": {}, "success": False}))
    with pytest.raises(CloudApiError) as err:
        client.Sandbox.pause("s", team_id="t")
    assert err.value.status_code == 200 and err.value.code == "InvalidParameter"
    assert client.Team.get_info("t").extra_fields == {"success": False}


def test_input_reset_does_not_make_a_required_numeric_response_nullable():
    client, tr = client_with(ok({}), ok({"quota": {"scalingCpuCoresPerMinute": None}}))
    client.Quota.update(tag_value="t", scaling_cpu_cores_per_minute=None, instance_count=0)
    assert tr.calls[0][1]["body"] == {"tagValue": "t", "scalingCpuCoresPerMinute": None, "instanceCount": 0}
    with pytest.raises(CloudResponseContractError):
        client.Quota.get_info(tag_value="t")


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
