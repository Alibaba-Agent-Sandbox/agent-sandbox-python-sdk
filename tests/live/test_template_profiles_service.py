"""Exercise preview template profiles against an authorized Team and image."""

import asyncio
import json
import os
import time
import uuid
from pathlib import Path
from runpy import run_path

import httpx
import pytest
from alibabacloud_credentials.client import Client as CredentialClient
from alibabacloud_credentials.models import Config

from agent_sandbox_sdk import AgentSandbox, CloudApiError, CloudResponseContractError, TemplateOperationError, UNSET
from agent_sandbox_sdk._control import native_payload


def _profile_ready(actual_id, expected_id, state):
    if actual_id is not UNSET and actual_id:
        assert actual_id == expected_id, "physical ID changed after Template.create"
    assert state != "error", "template build failed"
    return actual_id == expected_id and state == "ready"


def _waiting_for_accepted_members(error, received, default_size):
    missing = set(error.missing_sizes)
    if not missing or not missing < received.keys() or len(missing) != len(error.missing_sizes):
        return False
    observed_ids = {template_id for size, template_id in received.items() if size not in missing}
    expected_default = None if default_size in missing else received[default_size]
    return (error.template_id == expected_default and not error.causes and not error.template_writes
            and error.failed_template_id is None and error.creation_marker is None
            and len(error.remaining_template_ids) == len(observed_ids)
            and set(error.remaining_template_ids) == observed_ids)


def test_profile_readiness_only_retries_missing_sizes_from_the_same_create():
    default, second = (1, 2048), (4, 12288)
    ids = {default: "default", second: "second"}
    def waiting(default_id, missing, visible, **details):
        error = TemplateOperationError(default_id, remaining_template_ids=visible, missing_sizes=missing, **details)
        return _waiting_for_accepted_members(error, ids, default)
    assert waiting("default", [second], ["default"])
    assert waiting(None, [default], ["second"])
    assert not waiting("foreign", [second], ["foreign"])
    assert not waiting("default", [second], ["replacement"])
    assert not waiting("default", [(8, 16384)], ["default"])
    assert not waiting("default", [], ["default", "second"])
    assert not waiting("default", [second], ["default"], causes=[RuntimeError("build failed")])


def test_profile_readiness_checks_creation_receipt():
    assert not _profile_ready(UNSET, "accepted", "ready")
    assert not _profile_ready("accepted", "accepted", "building")
    assert _profile_ready("accepted", "accepted", "ready")
    with pytest.raises(AssertionError, match="ID changed"):
        _profile_ready("replacement", "accepted", "building")
    with pytest.raises(AssertionError, match="build failed"):
        _profile_ready("accepted", "accepted", "error")


@pytest.fixture(params=["sync", "async"])
def profile_mode(request):
    if request.param == "sync":
        yield "", lambda value: value
    else:
        loop = asyncio.new_event_loop()
        try:
            yield "Async", loop.run_until_complete
        finally:
            loop.run_until_complete(loop.shutdown_asyncgens())
            loop.close()


def _observed(method, receipt, **fields):
    result = {"method": method, "return_type": type(receipt).__name__, "http": receipt.api_metadata.status_code,
              "code": receipt.code, **fields}
    print("PROFILE_RESULT", json.dumps(result, sort_keys=True))


def _native(reader, action, team, template_id=None, **query):
    path = {"templateID": template_id} if template_id else {}
    response = reader._transport.request(
        action, path=path, query={"teamID": team, **query}, body=UNSET, headers={}, request_timeout=20,
    )
    return native_payload(action, response)[1]


def _owned_templates(reader, team, names, key, marker):
    """Recover this run's IDs even when Create or Delete lost its response."""
    found = {}
    query = {"resourceTags": [{"key": key, "value": marker}], "maxResults": 100}
    while True:
        page = _native(reader, "ListTemplates", team, **query)
        for row in page["templates"]:
            if row["teamID"] == team and row["name"] in names and any(
                tag.get("tagKey") == key and tag.get("tagValue") == marker for tag in row.get("resourceTags", [])
            ):
                found[row["templateID"]] = row["name"]
        token = page.get("nextToken")
        if not token:
            return found
        query["nextToken"] = token


def _find_created_sandbox(sandbox, call, team, tag_key, marker):
    """Use the run's unique metadata if the service accepted Create but its reply was lost."""
    deadline = time.monotonic() + 30
    while True:
        pages = sandbox.list(team_id=team, state=["running"], max_results=100)
        matching = []
        while pages.has_next:
            for item in call(pages.next_items()):
                if isinstance(item.metadata, dict) and item.metadata.get(tag_key) == marker:
                    matching.append(item.sandbox_id)
        if len(matching) == 1:
            return matching[0]
        if matching or time.monotonic() >= deadline:
            raise AssertionError(f"uncertain Sandbox.create: found {len(matching)} running instances with this run's tag")
        time.sleep(2)


def _profile_client(team):
    key = os.getenv("SANDBOX_API_KEY") or None
    return AgentSandbox(
        endpoint=(os.getenv("SANDBOX_POP_ENDPOINT") or os.getenv("SANDBOX_ENDPOINT")
                  or "sandbox.cn-hangzhou.aliyuncs.com"),
        sandbox_endpoint=os.getenv("E2B_API_URL") or None,
        api_key=key,
        api_key_team_id=team if key else None,
    )


@pytest.mark.parametrize(("pop_override", "team_gateway", "expected_pop", "expected_gateway"), [
    (None, None, "sandbox.cn-shanghai.aliyuncs.com", "api.cn-shanghai.e2b.fc.aliyuncs.com"),
    ("sandbox.cn-beijing.aliyuncs.com", None, "sandbox.cn-beijing.aliyuncs.com", "api.cn-beijing.e2b.fc.aliyuncs.com"),
    ("https://pop.example.test", "https://team.example.test", "pop.example.test", "team.example.test"),
])
def test_profile_and_example_clients_separate_the_pop_and_team_gateways(
    monkeypatch, profile_mode, pop_override, team_gateway, expected_pop, expected_gateway
):
    prefix, call = profile_mode
    monkeypatch.setenv("SANDBOX_ENDPOINT", "sandbox.cn-shanghai.aliyuncs.com")
    monkeypatch.setenv("SANDBOX_API_KEY", "local-test-key")
    monkeypatch.setenv("SANDBOX_POP_ENDPOINT", pop_override or "")
    monkeypatch.setenv("E2B_API_URL", team_gateway or "")
    credential = CredentialClient(Config(type="access_key", access_key_id="test-key-id", access_key_secret="test-key-secret"))
    monkeypatch.setattr("agent_sandbox_sdk._transport.CredentialClient", lambda: credential)
    requests = []

    def send(_client, request):
        requests.append((request.url.host, request.url.path, request.headers.get("x-acs-action"),
                         request.headers.get("x-api-key")))
        if request.headers.get("x-acs-action"):
            return httpx.Response(200, json={"teams": [], "pageNumber": 1, "pageSize": 100, "total": 0})
        return httpx.Response(200, json={"sandboxID": "instance", "state": "running"})

    async def async_send(client, request):
        return send(client, request)

    monkeypatch.setattr(httpx.Client, "send", send)
    monkeypatch.setattr(httpx.AsyncClient, "send", async_send)
    example = Path(__file__).resolve().parents[2] / "examples" / "_config.py"
    for create_client in (_profile_client, run_path(str(example))["client_for_team"]):
        client = create_client("test-team")
        assert call(getattr(client, prefix + "Team").list().next_items()) == []
        assert call(getattr(client, prefix + "Sandbox").get_info("instance", team_id="test-team")).state == "running"
        assert requests == [
            (expected_pop, "/pop/2026-08-20/teams", "ListTeams", None),
            (expected_gateway, "/sandboxes/instance", None, "local-test-key"),
        ]
        requests.clear()


@pytest.mark.skipif(os.getenv("SDK_LIVE_TEMPLATE_PROFILES") != "1", reason="requires an authorized Sandbox Team and template image")
def test_hosted_template_profiles(profile_mode, monkeypatch, request):
    prefix, call = profile_mode
    default_size = (2, 4096) if prefix else (1, 2048)
    configured = [{"cpu": 4, "memory_size": 12288}]
    if prefix:
        configured.append({"cpu": 2, "memory_size": 4096})
    monkeypatch.setenv("AGENT_SANDBOX_TEMPLATE_PROFILES", json.dumps(configured))
    team, image = os.environ["SANDBOX_TEAM_ID"], os.environ["SDK_ACCEPTANCE_TEMPLATE_IMAGE"]
    client, reader = _profile_client(team), _profile_client(team)
    template, read_template = (getattr(c, prefix + "Template") for c in (client, reader))
    sandbox, read_sandbox = (getattr(c, prefix + "Sandbox") for c in (client, reader))

    tag_key, marker = "sdk-profile-test", uuid.uuid4().hex[:10]
    name = "ms" + marker
    tags = [{"tag_key": tag_key, "tag_value": marker}]
    sizes = {default_size, (4, 12288)}
    names = {f"abx_{name}_{cpu}_{mb}" + ("_d" if (cpu, mb) == default_size else "") for cpu, mb in sizes}
    ids = {}  # Physical IDs and names from this run’s create receipts.
    default_id = sandbox_id = None
    def cleanup_templates():
        errors = []
        if default_id:
            try:
                deleted = call(template.delete(default_id, team_id=team))
                _observed("Template.delete", deleted, request_id_present=bool(deleted.request_id))
            except Exception as exc:
                errors.append(f"Template.delete: {exc}")
        original = dict(ids)
        try:
            original.update(_owned_templates(reader, team, names, tag_key, marker))
        except Exception as exc:
            errors.append(f"listing owned templates: {exc}")
        verified = 0
        manually_removed = []
        for template_id, cloud_name in sorted(original.items(), key=lambda entry: entry[1].endswith("_d")):
            try:
                try:
                    row = _native(reader, "GetTemplate", team, template_id)
                except CloudApiError as exc:
                    if exc.status_code != 404 or exc.code != "TemplateNotFound":
                        raise
                else:
                    if (row["templateID"], row["teamID"], row["name"]) != (template_id, team, cloud_name):
                        raise AssertionError("physical template identity changed")
                    _native(reader, "DeleteTemplate", team, template_id)
                    manually_removed.append(cloud_name)
                    try:
                        _native(reader, "GetTemplate", team, template_id)
                    except CloudApiError as exc:
                        if exc.status_code != 404 or exc.code != "TemplateNotFound":
                            raise
                    else:
                        raise AssertionError("physical template remains after deletion")
                verified += 1
            except Exception as exc:
                errors.append(f"{cloud_name}: {exc}")
        print("TEMPLATE_CLEANUP", json.dumps({"verified_404": verified, "owned_ids": len(original),
                                              "individual_deletions": len(manually_removed)}))
        if manually_removed:
            errors.append(f"individual cleanup required for {manually_removed}")
        assert not errors, errors

    def cleanup_sandbox():
        if sandbox_id:
            call(read_sandbox.kill(sandbox_id, team_id=team))
            with pytest.raises(CloudApiError) as stopped:
                call(read_sandbox.get_info(sandbox_id, team_id=team))
            assert stopped.value.status_code == 404
            assert stopped.value.code in (UNSET, None, "", 404, "404", "SandboxNotFound")

    # Separate teardown reports cleanup even when a business assertion has also failed.
    request.addfinalizer(cleanup_templates)
    request.addfinalizer(cleanup_sandbox)
    try:
        created = call(template.create(name, team_id=team, build_config={"image": image},
                                       runtime_config={"cpu": default_size[0], "memory_size": default_size[1],
                                                       "allow_internet_access": True},
                                       resource_tags=tags))
        ids.update((p.template_id, p.cloud_name) for p in created.template.profiles if isinstance(p.template_id, str) and p.template_id)
        assert isinstance(created.template.template_id, str) and created.template.template_id
        default_id = created.template.template_id
        ids[default_id] = f"abx_{name}_{default_size[0]}_{default_size[1]}_d"
        received = {(p.cpu, p.memory_size): p.template_id for p in created.template.profiles}
        assert received.keys() == sizes and received[default_size] == default_id and len(ids) == len(sizes)
        assert all(p.status is UNSET for p in created.template.profiles)
        labels = {p.template_id: f"<T{i}>" for i, p in enumerate(created.template.profiles, 1)}
        assert labels[default_id] == "<T1>"
        _observed("Template.create", created, template={"template_id": labels[default_id], "profiles": [
            {"cpu": p.cpu, "memory_size": p.memory_size, "template_id": labels[p.template_id]}
            for p in created.template.profiles
        ]})
    except TemplateOperationError as exc:
        if isinstance(exc.template_id, str) and exc.template_id:
            ids[exc.template_id] = f"abx_{name}_{default_size[0]}_{default_size[1]}_d"
        raise
    monkeypatch.delenv("AGENT_SANDBOX_TEMPLATE_PROFILES")

    deadline = time.monotonic() + 300

    def wait_ready(lookup_id):
        while time.monotonic() < deadline:
            try:
                reply = call(read_template.get_info(lookup_id, team_id=team, request_timeout=max(0.1, deadline - time.monotonic())))
            except TemplateOperationError as exc:
                if not _waiting_for_accepted_members(exc, received, default_size):
                    raise
            except CloudApiError as exc:
                if exc.status_code != 404 or exc.code != "TemplateNotFound":
                    raise
            else:
                item = reply.template
                assert (item.name, item.template_id) == (name, default_id)
                members = {(p.cpu, p.memory_size): p for p in item.profiles}
                assert len(item.profiles) == len(sizes) and members.keys() == sizes
                assert {p.cloud_name for p in item.profiles} == names
                ready = [_profile_ready(p.template_id, received[size], p.status.state if p.status is not UNSET else None)
                         for size, p in members.items()]
                if all(ready):
                    return reply
            time.sleep(min(2, max(0, deadline - time.monotonic())))
        pytest.fail("some accepted template IDs did not become visible and ready within five minutes")

    response = wait_ready(default_id)
    info = response.template
    profiles = {(p.cpu, p.memory_size): p for p in info.profiles}
    chosen = profiles[4, 12288].template_id
    assert chosen != default_id
    _observed("Template.get_info", response, ids_match_create=True, template={"template_id": labels[info.template_id], "profiles": [
        {"template_id": labels[p.template_id], "cpu": p.cpu, "memory_size": p.memory_size, "state": p.status.state}
        for p in info.profiles
    ]})
    wait_ready(chosen)
    pages = read_template.list(team_id=team, max_results=1, resource_tags=tags)
    listed = []
    while pages.has_next:
        page = call(pages.next_items())
        listed.extend((item.name, item.template_id) for item in page)
        _observed("Template.list", pages.last_result, templates=[{"template_id": labels[x.template_id]} for x in page],
                  has_next=pages.has_next)
    assert listed == [(name, default_id)]

    try:
        sb = call(sandbox.create(team_id=team, template_id=default_id, cpu=4, memory_size=12288,
                                 metadata={tag_key: marker}, network={"allow_public_traffic": False}, timeout=180))
    except CloudApiError as exc:
        sandbox_id = getattr(exc, "sandbox_id", None)
        uncertain = (isinstance(exc, CloudResponseContractError) or exc.status_code is UNSET
                     or exc.status_code == 408 or exc.status_code >= 500)
        if not sandbox_id and uncertain:
            sandbox_id = _find_created_sandbox(read_sandbox, call, team, tag_key, marker)
        raise
    sandbox_id = sb.sandbox_id
    assert sb.result.sandbox.template_id == default_id
    _observed("Sandbox.create", sb.result, return_type=type(sb).__name__,
              sandbox={"sandbox_id": "<S1>", "template_id": labels[sb.result.sandbox.template_id]})
    fresh = call(read_sandbox.connect(sandbox_id, team_id=team))
    observed = call(fresh.get_info())
    # The instance response reports MiB. Verify the allocated size independently of template selection.
    assert (observed.sandbox_id, observed.cpu, observed.extra_fields["memoryMB"]) == (sandbox_id, 4, 12288)
    assert observed.metadata[tag_key] == marker and "abx:profile-physical" not in observed.metadata
    command = call(fresh.commands.run("printf ready"))
    assert (command.stdout, command.exit_code) == ("ready", 0)

    deadline = time.monotonic() + 30
    while True:
        pages = read_sandbox.list(team_id=team, template_id=default_id, state=["running"], max_results=10)
        matching = []
        while pages.has_next:
            page = call(pages.next_items())
            matching.extend(page)
            if any(item.sandbox_id == sandbox_id for item in page):
                _observed("Sandbox.list", pages.last_result, sandboxes=[
                    {"sandbox_id": "<S1>" if item.sandbox_id == sandbox_id else "<other>",
                     "template_id": labels[item.template_id], "state": item.state} for item in page
                ], has_next=pages.has_next)
        if any(item.sandbox_id == sandbox_id for item in matching):
            assert all(item.template_id == default_id for item in matching)
            break
        assert time.monotonic() < deadline, "instance absent from the filtered running list"
        time.sleep(2)

    updated = call(template.update(chosen, team_id=team, runtime_config={"allow_internet_access": False}))
    assert updated.template.template_id == default_id
    _observed("Template.update", updated, template={"template_id": labels[updated.template.template_id]})
    for template_id in ids:
        row = _native(reader, "GetTemplate", team, template_id)
        assert row["templateID"] == template_id and row["runtimeConfig"]["internetAccess"] is False
    print(json.dumps({
        "Template.get_info.sizes": sorted(profiles), "Template.list.count": len(listed),
        "Sandbox.get_info.cpu": observed.cpu, "Sandbox.get_info.memoryMB": observed.extra_fields["memoryMB"],
        "commands.run": {"stdout": command.stdout, "exit_code": command.exit_code},
        "Template.update.physical_ids_verified": len(ids),
    }, sort_keys=True))
