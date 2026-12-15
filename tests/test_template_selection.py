"""Public size selection against a local POP HTTP service, in both call modes."""

import asyncio
from copy import deepcopy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from threading import Thread
from urllib.parse import parse_qs, urlsplit

from alibabacloud_credentials.client import Client as CredentialClient
from alibabacloud_credentials.models import Config
import pytest

from agent_sandbox_sdk import AgentSandbox, CloudApiError, CloudResponseContractError


@pytest.fixture(params=[False, True], ids=["sync", "async"])
def cloud(request):
    replies, calls = [], []

    class Handler(BaseHTTPRequestHandler):
        def dispatch(self):
            data = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            calls.append((self.headers["X-Acs-Action"], self.path, json.loads(data) if data else None,
                          dict(self.headers)))
            status, payload = replies.pop(0)
            encoded = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

        do_GET = do_POST = dispatch

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        client = AgentSandbox(
            endpoint=f"http://127.0.0.1:{server.server_port}",
            credential=CredentialClient(Config(type="access_key", access_key_id="test", access_key_secret="test")),
        )
        resource = client.AsyncSandbox if request.param else client.Sandbox

        def create(**kwargs):
            result = resource.create(team_id="t", request_timeout=2, **kwargs)
            return asyncio.run(result) if request.param else result

        try:
            yield replies, calls, create
        finally:
            server.shutdown()
            thread.join()


def envelope(**fields):
    return {"code": "OK", "message": "ok", "requestId": "service-request", **fields}


def template(template_id="plain", name="plain", cpu=1.5, memory=2048, *, tags=None):
    return {"templateId": template_id, "teamId": "t", "name": name, "templateType": "default",
            "qos": "default", "status": {"state": "ready"}, "resourceTags": tags or [],
            "runtimeConfig": {"cpu": cpu, "memorySize": memory}}


def member(template_id, cpu, memory, *, default=False, group="a" * 32):
    return template(template_id, f"abx_demo_{cpu}_{memory}" + ("_d" if default else ""), cpu, memory,
                    tags=[{"tagKey": "abx-profile-set", "tagValue": group},
                          {"tagKey": "abx-profile-sizes", "tagValue": "1x2048.2x4096.4x8192"}])


def created(template_id="service-selected"):
    return envelope(sandbox={"sandboxId": "s", "teamId": "t", "state": "running", "onTimeout": "kill",
                             "autoResume": False, "accessToken": "instance-test", "domain": "",
                             "envdVersion": "0.6.1", "templateId": template_id})


@pytest.mark.parametrize("source", [{"template_id": "id"}, {"template_name": "demo"}, {"snapshot_id": "snap"}])
def test_omitted_sizes_send_only_the_original_create(cloud, source, monkeypatch):
    replies, calls, create = cloud
    monkeypatch.setenv("AGENT_SANDBOX_TEMPLATE_PROFILES", "invalid unused configuration")
    replies.append((200, created()))
    sb = create(**source)
    assert sb.result.sandbox.template_id == "service-selected"
    assert len(calls) == 1 and calls[0][0] == "CreateSandbox"
    wire = {"template_id": "templateId", "template_name": "templateName", "snapshot_id": "snapshotId"}
    assert calls[0][2] == {wire[key]: value for key, value in source.items()}


@pytest.mark.parametrize(("cpu", "memory"), [(0.5, 2048), (0, 0), (-1.5, -7), (1.5, 2**40)])
def test_matching_physical_template_needs_no_profile_or_value_range_check(cloud, cpu, memory):
    replies, calls, create = cloud
    row = template(cpu=cpu, memory=memory, tags=[{"tagKey": "abx-profile-set", "tagValue": "broken"}])
    replies.extend([(200, envelope(template=row)), (200, created("plain"))])
    metadata = {"user": "value", "abx:profile-physical": "leave-this-unchanged"}
    before = deepcopy(metadata)
    sb = create(template_id="plain", cpu=cpu, memory_size=memory, metadata=metadata,
                api_headers={"X-Selection-Test": "same-options"})
    assert [call[0] for call in calls] == ["GetTemplate", "CreateSandbox"]
    assert calls[-1][2] == {"templateId": "plain", "metadata": metadata}
    assert all({key.lower(): value for key, value in call[3].items()}["x-selection-test"] == "same-options"
               for call in calls)
    assert metadata == before and sb.result.sandbox.template_id == "plain"


def test_group_selection_follows_tag_pages_without_requiring_the_default_member(cloud):
    replies, calls, create = cloud
    source, selected = member("large", 4, 8192), member("medium", 2, 4096)
    foreign = member("foreign", 2, 4096, group="b" * 32)
    replies.extend([(200, envelope(template=source)),
                    (200, envelope(templates=[foreign], nextToken="second")),
                    (200, envelope(templates=[selected])), (200, created("medium"))])
    sb = create(template_id="large", cpu=2, memory_size=4096)
    assert [call[0] for call in calls] == ["GetTemplate", "ListTemplates", "ListTemplates", "CreateSandbox"]
    for call in calls[1:3]:
        query = parse_qs(urlsplit(call[1]).query)
        assert json.loads(query["resourceTags"][0]) == [{"tagKey": "abx-profile-set", "tagValue": "a" * 32}]
    assert parse_qs(urlsplit(calls[2][1]).query)["nextToken"] == ["second"]
    assert calls[-1][2] == {"templateId": "medium"}
    assert sb.result.sandbox.template_id == "medium"


def test_logical_name_lookup_checks_all_pages_and_loads_only_relevant_missing_runtime(cloud):
    replies, calls, create = cloud
    default = member("default", 1, 2048, default=True)
    sparse = {key: value for key, value in default.items() if key != "runtimeConfig"}
    unrelated = {**sparse, "name": "abx_other_1_2048_d", "templateId": "other"}
    replies.extend([(200, envelope(templates=[unrelated], nextToken="next")),
                    (200, envelope(templates=[sparse])), (200, envelope(template=default)),
                    (200, envelope(templates=[member("medium", 2, 4096)])), (200, created("medium"))])
    sb = create(template_name="demo", cpu=2, memory_size=4096)
    assert [call[0] for call in calls] == ["ListTemplates", "ListTemplates", "GetTemplate", "ListTemplates", "CreateSandbox"]
    assert calls[2][1].endswith("/templates/default")
    assert calls[-1][2] == {"templateId": "medium"}
    assert sb.result.sandbox.template_id == "medium"


def test_literal_physical_name_uses_its_actual_fractional_size(cloud):
    replies, calls, create = cloud
    replies.extend([(200, envelope(templates=[template()])), (200, created("plain"))])
    create(template_name="plain", cpu=1.5, memory_size=2048)
    assert [call[0] for call in calls] == ["ListTemplates", "CreateSandbox"]
    assert calls[-1][2] == {"templateId": "plain"}


def test_name_lookup_ignores_unmarked_and_misnamed_sparse_rows(cloud):
    replies, calls, create = cloud
    unmarked = template("unmarked", "abx_demo_1_2048_d")
    del unmarked["runtimeConfig"]
    misnamed = member("misnamed", 1, 2048, default=True)
    misnamed["name"] = "abx_demo_arbitrary_suffix_d"
    del misnamed["runtimeConfig"]
    replies.append((200, envelope(templates=[unmarked, misnamed])))
    with pytest.raises(ValueError, match="exactly one"):
        create(template_name="demo", cpu=2, memory_size=4096)
    assert [call[0] for call in calls] == ["ListTemplates"]


@pytest.mark.parametrize("rows", ["omitted", None, {}])
def test_malformed_template_page_preserves_contract_error_and_request_id(cloud, rows):
    replies, calls, create = cloud
    payload = envelope() if rows == "omitted" else envelope(templates=rows)
    replies.append((200, {**payload, "requestId": "invalid-template-page"}))
    with pytest.raises(CloudResponseContractError) as error:
        create(template_name="demo", cpu=2, memory_size=4096)
    assert error.value.request_id == "invalid-template-page"
    assert [call[0] for call in calls] == ["ListTemplates"]


@pytest.mark.parametrize("replacement", [{"teamId": "other-team"}, {"templateId": ""}])
def test_selection_does_not_submit_an_unusable_or_cross_team_identity(cloud, replacement):
    replies, calls, create = cloud
    replies.append((200, {**envelope(template={**template(), **replacement}), "requestId": "wrong-identity"}))
    with pytest.raises(CloudResponseContractError) as error:
        create(template_id="plain", cpu=1.5, memory_size=2048)
    assert error.value.request_id == "wrong-identity"
    assert [call[0] for call in calls] == ["GetTemplate"]


def test_foreign_team_source_does_not_query_its_profile_members(cloud):
    replies, calls, create = cloud
    source = {**member("large", 4, 8192), "teamId": "other-team"}
    replies.append((200, {**envelope(template=source), "requestId": "foreign-source"}))
    with pytest.raises(CloudResponseContractError) as error:
        create(template_id="large", cpu=2, memory_size=4096)
    assert error.value.request_id == "foreign-source"
    assert [call[0] for call in calls] == ["GetTemplate"]


def test_sparse_name_candidate_cannot_change_identity_during_detail_lookup(cloud):
    replies, calls, create = cloud
    sparse = template()
    del sparse["runtimeConfig"]
    replies.extend([(200, envelope(templates=[sparse])),
                    (200, {**envelope(template=template("different")), "requestId": "changed-identity"})])
    with pytest.raises(CloudResponseContractError) as error:
        create(template_name="plain", cpu=1.5, memory_size=2048)
    assert error.value.request_id == "changed-identity"
    assert [call[0] for call in calls] == ["ListTemplates", "GetTemplate"]


@pytest.mark.parametrize("source", ["id", "name", "group"])
def test_read_denial_preserves_the_service_error_and_never_creates(cloud, source):
    replies, calls, create = cloud
    if source == "group":
        replies.append((200, envelope(template=member("large", 4, 8192))))
    replies.append((403, {"code": "Forbidden", "message": "read denied", "requestId": "read-denied"}))
    with pytest.raises(CloudApiError) as error:
        create(**({"template_name": "demo"} if source == "name" else {"template_id": "large"}),
               cpu=2, memory_size=4096)
    assert (error.value.status_code, error.value.code, error.value.request_id) == (403, "Forbidden", "read-denied")
    assert not any(call[0] == "CreateSandbox" for call in calls)


@pytest.mark.parametrize("source", ["name", "group"])
def test_ambiguous_template_identity_never_creates(cloud, source):
    replies, calls, create = cloud
    if source == "group":
        replies.append((200, envelope(template=member("large", 4, 8192))))
        rows = [member("one", 2, 4096), member("two", 2, 4096)]
    else:
        rows = [template("one", "demo", 2, 4096), template("two", "demo", 2, 4096)]
    replies.extend([(200, envelope(templates=rows[:1], nextToken="second")),
                    (200, envelope(templates=rows[1:]))])
    with pytest.raises(ValueError, match="exactly one|unique"):
        create(**({"template_name": "demo"} if source == "name" else {"template_id": "large"}),
               cpu=2, memory_size=4096)
    assert not any(call[0] == "CreateSandbox" for call in calls)


@pytest.mark.parametrize("mismatch", ["plain", "missing", "drift"])
def test_no_matching_cloud_size_does_not_create(cloud, mismatch):
    replies, calls, create = cloud
    source = template() if mismatch == "plain" else member("large", 4, 8192)
    replies.append((200, envelope(template=source)))
    if mismatch != "plain":
        drift = member("medium", 2, 4096)
        drift["runtimeConfig"]["cpu"] = 3
        replies.append((200, envelope(templates=[] if mismatch == "missing" else [drift])))
    with pytest.raises(ValueError, match="matching|unique"):
        create(template_id=source["templateId"], cpu=2, memory_size=4096)
    assert not any(call[0] == "CreateSandbox" for call in calls)


@pytest.mark.parametrize("options", [{"cpu": 1}, {"memory_size": 2048},
                                    {"cpu": float("inf"), "memory_size": 2048},
                                    {"cpu": 1, "memory_size": 1.5},
                                    {"snapshot_id": "s", "cpu": 1, "memory_size": 2048}])
def test_unrepresentable_selection_fails_before_any_request(cloud, options):
    _, calls, create = cloud
    if "snapshot_id" not in options:
        options = {"template_id": "plain", **options}
    with pytest.raises((ValueError, TypeError)):
        create(**options)
    assert calls == []


def test_repeated_selection_cursor_preserves_the_failing_read_request_id(cloud):
    replies, calls, create = cloud
    replies.extend([(200, envelope(templates=[], nextToken="again")),
                    (200, {**envelope(templates=[], nextToken="again"), "requestId": "repeated-page"})])
    with pytest.raises(CloudResponseContractError) as error:
        create(template_name="demo", cpu=2, memory_size=4096)
    assert error.value.request_id == "repeated-page"
    assert [call[0] for call in calls] == ["ListTemplates", "ListTemplates"]
