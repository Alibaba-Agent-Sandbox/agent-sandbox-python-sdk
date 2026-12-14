"""Verify report redaction locally without requesting or changing cloud credentials."""

import asyncio
import importlib.util
import io
import json
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from agent_sandbox_sdk import UNSET, models


spec = importlib.util.spec_from_file_location("team_key_probe", Path(__file__).with_name("team_keys.py"))
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


def test_sandbox_read_preserves_the_actual_successful_http_status():
    agent = object.__new__(probe.KeyProbe)
    agent.team_id, agent.mode, agent.report = "team", "sync", io.StringIO()
    page = SimpleNamespace(last_metadata=SimpleNamespace(status_code=206),
                           last_result=[], next_items=lambda: [])
    client = SimpleNamespace(Sandbox=SimpleNamespace(list=lambda **_: page))
    assert asyncio.run(agent.sandbox_read(client, show_page=True)) == 206
    assert json.loads(agent.report.getvalue())["http"] == 206


@pytest.mark.parametrize(("method", "result_type"), [
    ("ApiKey.create", models.ApiKeyCreateResult),
    ("ApiKey.update", models.ApiKeyUpdateResult),
    ("ApiKey.reset", models.ApiKeyResetResult),
])
def test_receipt_contains_only_allowed_fields_from_the_returned_model(method, result_type):
    secret = "private-fixture-value"
    metadata = models.ApiMetadata(status_code=200, request_id=secret, headers={"Authorization": secret})
    name = "sdk-key-3bc2ffdab36d41-key"
    key = models.ApiKeyInfo(api_metadata=metadata, name=name, api_key_id=secret, team_id=secret,
                            api_key_value=secret, api_key_mask="partial-key-mask", user_id=secret,
                            username=secret, resource_group_id=secret, status="active", extra_fields={"debug": secret})
    result = result_type(api_metadata=metadata, api_key=key, request_id=secret, message=secret, code="200")
    agent = object.__new__(probe.KeyProbe)
    agent.key_names, agent.mode, agent.report = {name}, "sync", io.StringIO()
    arguments = {"team_id": secret, "name": name} if method == "ApiKey.create" else {"api_key_id": secret}
    agent.record_return(method, result, **arguments)
    report = agent.report.getvalue()
    assert secret not in report and "partial-key-mask" not in report
    row = json.loads(report)
    assert row["return_type"] == result_type.__name__
    if method == "ApiKey.create":
        assert row["sample_stdout"] == (
            f"ApiKeyCreateResult {{'http': 200, 'name': '{name}', 'status': 'active', 'has_value': True}}")
    if method == "ApiKey.reset":
        assert row["sample_stdout"] == "ApiKeyResetResult {'http': 200, 'same_key_id': True, 'has_value': True}"
    if method == "ApiKey.update":
        assert row["sample_stdout"] == "ApiKeyUpdateResult {'http': 200, 'code': '200', 'message': '<message>'}"
    assert row["method"] == method
    assert row["input"] == ({"team_id": "<team-id>", "name": name} if method == "ApiKey.create"
                            else {"api_key_id": "<key-id>"})
    assert row["output"] == {
        "api_metadata": {"status_code": 200}, "message": "<message>", "code": "200", "request_id": "<request-id>",
        "api_key": {"name": name, "api_key_id": "<key-id>", "team_id": "<team-id>", "status": "active",
                    "api_key_value": "<redacted>"},
    }


def test_key_sample_preserves_empty_fields_on_a_typed_result_and_body_keys_on_delete():
    metadata = models.ApiMetadata(status_code=200, headers={})
    deleted = models.OperationSuccessResult(api_metadata=metadata, code="200", message="success")
    assert probe.key_return(deleted, set()) == {"api_metadata": {"status_code": 200}, "code": "200", "message": "success"}
    sparse = models.ApiKeyUpdateResult(api_metadata=metadata, api_key=UNSET)
    assert probe.key_return(sparse, set()) == {
        "api_metadata": {"status_code": 200}, "code": None, "message": None, "request_id": None,
    }
    read = models.ApiKeyGetResult(api_metadata=metadata, api_key=models.ApiKeyInfo(
        api_metadata=metadata, name="private-name", expire_time="private-date", status="unrecognized-value"))
    assert probe.key_return(read, set())["api_key"] == {"name": "<key-name>", "status": "<status>"}


def test_preflight_failure_has_no_write_and_redacts_service_error():
    agent = probe.KeyProbe(SimpleNamespace(region="cn-hangzhou", direction="sync"), io.StringIO())
    private = "private-exception-value"

    def denied(**_):
        raise probe.CloudApiError(status_code=403, code=private, message=private, headers={"Authorization": private})

    agent.teams = SimpleNamespace(list=denied)
    with pytest.raises(probe.CloudApiError):
        asyncio.run(agent.run())
    report = agent.report.getvalue()
    assert private not in report
    start, failure = map(json.loads, report.splitlines())
    assert start["method"] == failure["method"] == "Team.list (read-only preflight)"
    assert start["utc"] <= failure["utc"] and failure["elapsed_seconds"] >= 0
    assert failure["http"] == 403 and failure["code"] == "<unlisted>"


@pytest.mark.parametrize("conflicting_receipt", [False, True])
def test_gen2_key_workload_uses_tagged_physical_template_and_checks_cleanup(conflicting_receipt):
    agent = probe.KeyProbe(SimpleNamespace(region="cn-hangzhou", direction="sync",
                          workload="gen2", gen2_image="test-image"), io.StringIO())
    agent.team_id = "test-team"
    owned, deleted = [], []

    def listing(**_):
        class Page:
            has_next = True

            def next_items(self):
                self.has_next = False
                return list(owned)
        return Page()

    def create(name, *, team_id, resource_tags, build_config, **_):
        assert team_id == agent.team_id and build_config["image"] == "test-image"
        row = SimpleNamespace(name=name, team_id=team_id, template_id="physical", template_type=probe.UNSET,
                              status=SimpleNamespace(state="ready"),
                              resource_tags=[SimpleNamespace(**tag) for tag in resource_tags])
        owned.append(row)
        return SimpleNamespace(template=SimpleNamespace(template_id="foreign" if conflicting_receipt else "physical"),
                               api_metadata=SimpleNamespace(status_code=200))

    def get_info(template_id, *, team_id):
        assert template_id == "physical" and team_id == agent.team_id
        if not owned:
            raise probe.CloudApiError(status_code=404, code="TemplateNotFound")
        return SimpleNamespace(template=owned[0])

    def delete(template_id, *, team_id):
        assert template_id == "physical" and team_id == agent.team_id
        deleted.append(template_id)
        owned.clear()
        return SimpleNamespace(api_metadata=SimpleNamespace(status_code=200))

    agent.client = SimpleNamespace(Template=SimpleNamespace(create=create, list=listing, get_info=get_info, delete=delete))

    async def run():
        async with agent.gen2_template() as template_id:
            assert not conflicting_receipt and template_id == "physical"

    if conflicting_receipt:
        with pytest.raises(RuntimeError, match="conflicting template identity"):
            asyncio.run(run())
    else:
        asyncio.run(run())
    assert deleted == ["physical"] and agent.removed_gen2_template and not agent.gen2_template_pending


@pytest.mark.parametrize("direction", ["sync", "async"])
@pytest.mark.parametrize("fail_at", [2, 3])
def test_workload_rejects_an_unrelated_404_during_cleanup(monkeypatch, direction, fail_at):
    agent = probe.KeyProbe(SimpleNamespace(region="cn-hangzhou", direction=direction), io.StringIO())
    agent.team_id = "test-team"
    row = SimpleNamespace(sandbox_id="test-id", metadata={"sdkKeyProbe": agent.name})
    reads, deletes, content = [], [], {}

    def detail(sid, *, team_id):
        reads.append(sid)
        if len(reads) == fail_at:
            raise probe.CloudApiError(status_code=404, code="InvalidAction")
        return row

    def write(path, data, **kwargs):
        content[path] = data
        return SimpleNamespace(path=path)

    row.files = SimpleNamespace(write=write, read=lambda path, **kwargs: content[path])

    def kill(sid, *, team_id):
        deletes.append(sid)
        return SimpleNamespace(api_metadata=SimpleNamespace(status_code=204))

    sandbox = SimpleNamespace(create=lambda **kwargs: row, get_info=detail, kill=kill)
    caller = SimpleNamespace(Sandbox=sandbox, AsyncSandbox=sandbox)
    monkeypatch.setattr(probe, "AgentSandbox", lambda **_: caller)
    with pytest.raises(probe.CloudApiError) as caught:
        asyncio.run(agent.sandbox_workload(caller, "synthetic-key", "owned-template"))
    assert caught.value.code == "InvalidAction" and agent.sandbox_pending
    assert deletes == ([row.sandbox_id] if fail_at == 3 else [])


@pytest.mark.parametrize("uncertain", [True, False], ids=["lost-create-receipt", "foreign-metadata"])
def test_workload_reconciles_one_owned_sandbox_and_preserves_foreign_resources(monkeypatch, uncertain):
    agent = probe.KeyProbe(SimpleNamespace(region="cn-hangzhou", direction="sync"), io.StringIO())
    agent.team_id = "test-team"
    row = SimpleNamespace(sandbox_id="test-id", metadata={"sdkKeyProbe": agent.name if uncertain else "unrelated"})
    deletes = []

    def create(**_):
        if uncertain:
            raise TimeoutError("test lost receipt")
        return SimpleNamespace(sandbox_id=row.sandbox_id)

    def detail(sid, *, team_id):
        assert (sid, team_id) == (row.sandbox_id, agent.team_id)
        if deletes:
            raise probe.CloudApiError(status_code=404)
        return row

    def pages(**_):
        page = SimpleNamespace(has_next=True)
        def next_items():
            page.has_next = False
            return [row]
        page.next_items = next_items
        return page

    def kill(sid, *, team_id):
        deletes.append((sid, team_id))
        return SimpleNamespace(api_metadata=SimpleNamespace(status_code=204))

    caller = SimpleNamespace(Sandbox=SimpleNamespace(create=create, kill=kill))
    observer = SimpleNamespace(Sandbox=SimpleNamespace(get_info=detail, list=pages))
    monkeypatch.setattr(probe, "AgentSandbox", lambda **_: observer)
    async def empty_templates():
        return {}
    agent.native_templates = empty_templates
    with pytest.raises(TimeoutError if uncertain else RuntimeError):
        asyncio.run(agent.sandbox_workload(caller, "synthetic-key"))
    assert deletes == ([(row.sandbox_id, agent.team_id)] if uncertain else [])
    assert agent.sandbox_pending == (not uncertain)


def test_delete_requires_visible_inactive_status_and_revocation_before_sending_delete(monkeypatch):
    agent = probe.KeyProbe(SimpleNamespace(region="cn-hangzhou", direction="sync"), io.StringIO())
    agent.team_id, agent.key_id, agent.key_names = "test-team", "test-id", {"test-name"}
    events = []
    statuses = iter(["active", "active", "inactive"])
    metadata = models.ApiMetadata(status_code=200, headers={})

    async def poll(read, label):
        for _ in range(4):
            value = await read()
            if value:
                return value
        raise AssertionError(label)

    async def owned_key():
        status = next(statuses)
        events.append(status)
        return SimpleNamespace(status=status)

    def update(key_id, *, team_id, status):
        assert key_id == agent.key_id and team_id == agent.team_id and status == "inactive"
        events.append("update")
        return models.ApiKeyUpdateResult(api_metadata=metadata, api_key=UNSET)

    def delete(key_id, *, team_id):
        assert key_id == agent.key_id and team_id == agent.team_id and events[-1] == "denied"
        events.append("delete")
        return models.OperationSuccessResult(api_metadata=metadata)

    async def check_access(value, allowed):
        assert value == "synthetic" and allowed is False
        events.append("denied")
        return 403

    async def gone():
        events.append("absent")
        return True

    agent.keys = SimpleNamespace(update=update, delete=delete)
    agent.owned_key, agent.check_access, agent.key_gone = owned_key, check_access, gone
    monkeypatch.setattr(probe, "wait_for", poll)
    asyncio.run(agent.delete_key("synthetic"))
    assert events == ["active", "update", "active", "inactive", "denied", "delete", "absent", "denied"]
    assert agent.key_id is None and not agent.key_names


@pytest.mark.parametrize("case", ["owned", "wrong-action", "already-in-baseline", "alias", "multiple-new", "foreign-team",
                                  "out-of-window", "fraction-before-submit", "no-confirmed-sandbox"])
def test_native_template_cleanup_only_removes_verifiable_new_base(case):
    agent = probe.KeyProbe(SimpleNamespace(region="cn-hangzhou", direction="sync"), io.StringIO())
    agent.team_id = "owned-team"
    agent.confirmed_sandbox_id = None if case == "no-confirmed-sandbox" else "own-sandbox"
    template_id = "base" if case == "alias" else "test-template-id"
    agent.template_baseline = {template_id} if case == "already-in-baseline" else set()
    agent.template_started = datetime(2026, 11, 4, 12, 0, 0, 550000, tzinfo=timezone.utc)
    agent.template_ended = datetime(2026, 11, 4, 12, 0, 1, tzinfo=timezone.utc)
    created = "2026-11-03T12:00:00Z" if case == "out-of-window" else "2026-11-04T12:00:00Z"
    if case == "fraction-before-submit":
        created = "2026-11-04T12:00:00.400000Z"
    row = SimpleNamespace(template_id=template_id, team_id=agent.team_id, team_name=agent.name,
                          name="base", created_time=created, code="200")
    available = {template_id: row}
    if case == "multiple-new":
        available["another-id"] = row
    deletes = []

    async def listing():
        return dict(available)

    async def owned():
        return agent.team_id

    def get(sid, request):
        assert sid == template_id and request.team_id == agent.team_id
        if sid not in available:
            raise probe.ResponseException(status_code=404, code="InvalidAction" if case == "wrong-action" else "TemplateNotFound")
        detail = SimpleNamespace(**vars(row))
        if case == "foreign-team":
            detail.team_id = "another-team"
        return SimpleNamespace(status_code=200, body=detail)

    def delete(sid, request):
        assert request.team_id == agent.team_id
        deletes.append(sid)
        del available[sid]
        return SimpleNamespace(status_code=200, body=SimpleNamespace(code="200"))

    agent.native_templates, agent.owned_team = listing, owned
    agent.native_models = SimpleNamespace(GetTemplateRequest=SimpleNamespace, DeleteTemplateRequest=SimpleNamespace)
    agent.native = SimpleNamespace(get_template=get, delete_template=delete)
    if case == "wrong-action":
        with pytest.raises(probe.ResponseException) as caught:
            asyncio.run(agent.remove_generated_base())
        assert caught.value.code == "InvalidAction"
    elif case in ("owned", "already-in-baseline"):
        assert asyncio.run(agent.remove_generated_base()) is (case == "owned")
    else:
        with pytest.raises(RuntimeError):
            asyncio.run(agent.remove_generated_base())
    assert deletes == ([template_id] if case in ("owned", "wrong-action") else [])


@pytest.mark.parametrize("case", ["owned-removal", "unknown-outcome", "without-removal", "inventory-changed"])
def test_team_delete_retry_requires_confirmed_removal_and_unchanged_empty_team(monkeypatch, case):
    agent = probe.KeyProbe(SimpleNamespace(region="cn-hangzhou", direction="sync"), io.StringIO())
    agent.team_id = "test-team"
    calls = []

    async def owned():
        calls.append("owner")
        return agent.team_id

    async def keys():
        calls.append("keys")
        return []

    async def templates():
        calls.append("templates")
        return {"borrowed": object()} if case == "inventory-changed" else {}

    def delete(team_id):
        assert team_id == agent.team_id
        calls.append("delete")
        if calls.count("delete") == 1:
            if case == "unknown-outcome":
                raise TimeoutError("connection interrupted")
            raise probe.CloudApiError(status_code=409, code="Conflict.TeamHasTemplates")
        return SimpleNamespace(api_metadata=SimpleNamespace(status_code=200))

    def detail(_):
        if calls.count("delete") == 2:
            raise probe.CloudApiError(status_code=404, code="TeamNotFound")
        return object()

    async def immediate(_):
        pass

    async def poll(read, label):
        if not await read():
            raise TimeoutError(label)
        return True

    agent.owned_team, agent.key_list, agent.native_templates = owned, keys, templates
    agent.teams = SimpleNamespace(get_info=detail, delete=delete, list=lambda **_: SimpleNamespace(has_next=False))
    monkeypatch.setattr(probe, "wait_for", poll)
    monkeypatch.setattr(probe.asyncio, "sleep", immediate)
    if case == "owned-removal":
        asyncio.run(agent.delete_team(True))
        assert calls == ["delete", "owner", "keys", "templates", "delete"]
    else:
        with pytest.raises((TimeoutError, RuntimeError)):
            asyncio.run(agent.delete_team(case != "without-removal"))
        assert calls.count("delete") == 1


@pytest.mark.parametrize("mode", ["sync", "async"])
@pytest.mark.parametrize("outcome", ["success", "read-failed", "lost-response", "borrowed", "denied", "sparse"])
def test_automatic_key_requires_its_own_create_receipt(monkeypatch, mode, outcome):
    from unittest.mock import AsyncMock

    agent = probe.KeyProbe(SimpleNamespace(region="cn-hangzhou", direction=mode), io.StringIO())
    agent.team_id = "test-team"
    client = probe.AgentSandbox(endpoint=agent.endpoint, create_api_key_if_missing=True)
    api = agent.resource(client, "ApiKey")
    key = SimpleNamespace(team_id=agent.team_id, api_key_id="issued", name=probe.AUTO_KEY_NAME,
                          api_key_value="private-test-value", api_key_mask="***")

    def create(**kwargs):
        if outcome == "denied":
            raise probe.CloudApiError(status_code=403)
        if outcome == "sparse":
            key.name = probe.UNSET
        if outcome == "lost-response":
            raise TimeoutError("unknown result")
        return SimpleNamespace(api_key=key)

    api.create = AsyncMock(side_effect=create) if mode == "async" else staticmethod(create)
    monkeypatch.setattr(probe, "AgentSandbox", lambda **kw: client)
    agent.key_list = AsyncMock(return_value=[])
    agent.owned_key = AsyncMock(return_value=key)
    agent.delete_key = AsyncMock()

    async def read(owner, *, show_page=False):
        if show_page and outcome != "borrowed":
            result = await probe.resolve(agent.resource(owner, "ApiKey").create(
                team_id=agent.team_id, name=probe.AUTO_KEY_NAME))
            assert result.api_key is key
            if outcome == "read-failed":
                raise RuntimeError("after issuance")
        return 200

    agent.sandbox_read = read
    if outcome == "denied":
        with pytest.raises(probe.CloudApiError) as exc:
            asyncio.run(agent.automatic_key())
        assert exc.value.status_code == 403 and not agent.key_names
    elif outcome in ("success", "sparse"):
        asyncio.run(agent.automatic_key())
        agent.delete_key.assert_awaited_once_with(key.api_key_value)
    else:
        with pytest.raises((RuntimeError, TimeoutError), match="unknown result|after issuance|no independently"):
            asyncio.run(agent.automatic_key())
        agent.delete_key.assert_not_awaited()
        if outcome == "lost-response":
            with pytest.raises(RuntimeError, match="receipt unavailable"):
                asyncio.run(agent.finish())
    assert agent.key_id == ("issued" if outcome in ("success", "read-failed", "sparse") else None)
    assert key.api_key_value not in agent.report.getvalue()
