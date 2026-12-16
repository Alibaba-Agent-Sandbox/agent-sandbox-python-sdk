"""Observable resource-model behavior against a controlled cloud transport."""

import asyncio
import inspect

import httpx
import pytest

from agent_sandbox_sdk import AgentSandbox, models
from agent_sandbox_sdk._common import UNSET
from agent_sandbox_sdk._control import CloudApiError, CloudResponseContractError
from agent_sandbox_sdk._pagination import PaginationContractError
from agent_sandbox_sdk._recipe import TemplateBuilder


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
    client = AgentSandbox(endpoint="https://sandbox.example.test")
    client._transport = transport
    return client, transport


def ok(body):
    return 200, {"x-acs-request-id": "request-1"}, body


@pytest.mark.parametrize("resource,member,identity,arguments", [
    ("Volume", "volume", "volumeID", {"name": "work", "team_id": "team",
                                            "oss_volume_config": {"bucket_name": "bucket", "endpoint": "oss.example.test"}}),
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


def test_resource_methods_enforce_their_python_signatures():
    client, transport = client_with()
    with pytest.raises(TypeError):
        client.Sandbox.create(template="base", team_id="id")
    with pytest.raises(TypeError):
        client.Snapshot.list(limit=3)
    with pytest.raises(TypeError):
        client.Snapshot.delete("snapshot")
    assert not transport.calls


def test_nested_properties_maps_and_false_values_use_their_real_wire_contract():
    client, transport = client_with(ok({"volume": {"volumeID": "id", "teamID":"team"}}))
    client.Volume.create("report", team_id="team", oss_volume_config={"bucket_name": "bucket", "bucket_path": "/folder", "endpoint": "oss.example.test"})
    assert transport.calls[0][1]["body"] == {
        "volumeName": "report", "teamID": "team",
        "ossVolumeConfig": {"bucketName": "bucket", "bucketPath": "/folder", "endpoint": "oss.example.test"},
    }
    with pytest.raises(TypeError, match="bucket_name"):
        client.Volume.create("report", team_id="t", oss_volume_config={"bucketName": "bucket"})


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


def test_results_preserve_success_receipt_and_real_request_id():
    client, _ = client_with((200, {}, {"code": "200", "message": "success", "requestId": "delete-result"}))
    receipt = client.Volume.delete("vol", team_id="t")
    assert isinstance(receipt, models.OperationSuccessResult)
    assert receipt.api_metadata.status_code == 200 and receipt.request_id == "delete-result"
    assert receipt == {"code": "200", "message": "success", "request_id": "delete-result"}


def test_disabled_or_nonsuccessful_business_response_prevents_success():
    client, _ = client_with((403, {"Set-Cookie": "sensitive", "X-Request-Id": "rid"},
                             {"Code": "Denied", "Message": "sensitive", "AccessDeniedDetail": {"scope": "team"}}),
                            ok({"code": "Denied"}), ok({"success": False, "code": "Forbidden"}))
    with pytest.raises(CloudApiError) as err:
        client.Volume.get_info("vol", team_id="t")
    assert err.value.status_code == 403 and err.value.code == "Denied" and err.value.request_id == "rid"
    assert err.value.access_denied_detail == {"scope": "team"}
    assert "sensitive" not in str(err.value) and "Set-Cookie" not in err.value.headers
    with pytest.raises(CloudApiError):
        client.Volume.get_info("vol", team_id="t")
    with pytest.raises(CloudApiError):
        client.Snapshot.get_info("s", team_id="t")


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
        ok({"snapshots": [{"snapshotID": "snap", "teamID": "t"}]}),
    )
    tags = [{"tag_key": "app", "tag_value": "one"}]
    pager = client.Snapshot.list(team_id="t", resource_tags=tags, max_results=2)
    tags[0]["tag_value"] = "two"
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


def test_repeated_cursor_keeps_real_last_page():
    client, _ = client_with(ok({"snapshots": [], "nextToken": "already"}))
    page = client.Snapshot.list(team_id="t", next_token="already")
    with pytest.raises(PaginationContractError) as err:
        page.next_items()
    assert not page.has_next and err.value.last_result is page.last_result


def test_template_null_sparse_and_sandbox_vpc_shapes():
    from agent_sandbox_sdk._control import _prepare

    client, _ = client_with()
    def prepared(method, action, *args, **kwargs):
        bound = inspect.signature(method).bind(*args, **kwargs)
        bound.apply_defaults()
        return _prepare(action, bound.arguments)["body"]

    assert prepared(client.Template.update, "UpdateTemplate", "tpl", team_id="t",
                    runtime_config={"egress_vpc_config": None}) == {
        "runtimeConfig": {"egressVpcConfig": None}
    }
    vpc = {"vpc_id": "vpc", "v_switch_ids": ["vs"], "security_group_id": "sg"}
    values = prepared(client.Sandbox.create, "CreateSandbox", team_id="t", template_id="tpl",
                      egress_vpc_config=vpc, env_vars={"MixedCase_UserKey": "value"})
    assert values["egressVpcConfig"] == {"vpcId": "vpc", "vSwitchIds": ["vs"], "securityGroupId": "sg"}
    assert values["envVars"] == {"MixedCase_UserKey": "value"}


def test_layer_accepts_the_same_image_recipe_as_a_dictionary():
    client, tr = client_with(ok({"templateID": "layer1"}))
    recipe = TemplateBuilder().from_image("image")
    client.Template.create("layer", team_id="t", template_type="layer", build_config=recipe)
    body = tr.calls[0][1]["body"]
    assert body["templateType"] == "layer"
    assert body["runtimeConfig"] == {"sandboxConfig": {"image": "image"}}


def test_control_transport_error_keeps_cause_while_async_cancel_propagates():
    original = httpx.ReadTimeout("sensitive transport detail")
    client, _ = client_with(original, httpx.ConnectError("sensitive detail"), asyncio.CancelledError())
    with pytest.raises(CloudApiError) as err:
        client.Volume.get_info("vol", team_id="t")
    assert err.value.cause is original and err.value.status_code is UNSET
    assert "sensitive" not in str(err.value)
    with pytest.raises(CloudApiError) as err:
        asyncio.run(client.AsyncVolume.get_info("vol", team_id="t"))
    assert isinstance(err.value.cause, httpx.ConnectError)
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(client.AsyncVolume.get_info("vol", team_id="t"))
