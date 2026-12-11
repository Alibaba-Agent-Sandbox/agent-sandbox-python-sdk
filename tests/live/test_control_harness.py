"""Check that the live inventory reports missing coverage and cannot delete a foreign template."""
import asyncio
import importlib.util
import io
import json
from pathlib import Path
from types import SimpleNamespace

import pytest


spec = importlib.util.spec_from_file_location("control_probe", Path(__file__).with_name("control.py"))
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


@pytest.mark.parametrize("case", ["active-despite-empty-list", "list-lags", "listed-after-detail-404"])
def test_confirm_team_deleted_requires_independent_detail_and_filtered_list(monkeypatch, case):
    methods = []
    active = SimpleNamespace(team=SimpleNamespace(team_id="owned", name="run", status="active"))

    async def no_wait(_):
        pass

    async def call(method, **args):
        methods.append(method)
        if method == "Team.get_info":
            assert args["team_id"] == "owned" and args["want_missing"]
            calls.absent = case != "active-despite-empty-list"
            return None if calls.absent else active
        assert method == "Team.list" and args["name"] == "run"
        if case == "listed-after-detail-404" or (case == "list-lags" and methods.count("Team.list") == 1):
            return [active.team]
        return []

    monkeypatch.setattr(probe.asyncio, "sleep", no_wait)
    calls = SimpleNamespace(call=call)
    if case == "list-lags":
        asyncio.run(probe.confirm_team_deleted(calls, "owned", "run"))
        assert methods == ["Team.get_info", "Team.list", "Team.list"]
    elif case == "active-despite-empty-list":
        with pytest.raises(RuntimeError, match="unconfirmed by ID"):
            asyncio.run(probe.confirm_team_deleted(calls, "owned", "run"))
        assert "Team.list" not in methods
    else:
        with pytest.raises(RuntimeError, match="unconfirmed by filtered list"):
            asyncio.run(probe.confirm_team_deleted(calls, "owned", "run"))


@pytest.mark.parametrize(("case", "error", "message", "removed"), [
    ("conflicting_receipt", AssertionError, "business assertion", ["ours"]),
    ("delayed_list", RuntimeError, "did not become ready", ["ours"]),
    ("foreign_detail", RuntimeError, "cleanup unconfirmed", []),
])
def test_cleanup_requires_ownership_even_if_the_template_list_lags(monkeypatch, case, error, message, removed):
    monkeypatch.setenv("SDK_ACCEPTANCE_OWNED_TEAM_ID", "team")
    monkeypatch.setenv("SDK_ACCEPTANCE_TEMPLATE_IMAGE", "example-image")
    events = []
    owned = []
    deleted = []

    async def no_wait(_):
        pass

    monkeypatch.setattr(probe.asyncio, "sleep", no_wait)

    async def call(method, *, stage="read", **args):
        events.append(method)
        if method == "Template.create":
            owned.append(SimpleNamespace(name=args["name"], team_id="team", template_type="default",
                template_id="ours", resource_tags=[SimpleNamespace(**tag) for tag in args["resource_tags"]]))
            template_id = "ours" if case == "delayed_list" else "foreign"
            return SimpleNamespace(template=SimpleNamespace(template_id=template_id))
        if method == "Template.list":
            return list(owned) if case == "conflicting_receipt" else []
        if method == "Template.get_info":
            if case == "foreign_detail":
                assert args["template_id"] == "foreign"
                return SimpleNamespace(template=SimpleNamespace(name="another-owners-template"))
            assert args["template_id"] == "ours"
            calls.absent = not owned
            return SimpleNamespace(template=owned[0]) if owned else None
        assert method == "Template.delete" and args["template_id"] == "ours"
        deleted.append(args["template_id"])
        owned.clear()

    calls = SimpleNamespace(call=call)
    with pytest.raises(error, match=message):
        asyncio.run(probe.owned_template(calls))
    assert deleted == removed and "Template.update" not in events


@pytest.mark.parametrize("scenario,read_group", [
    (probe.owned_team, "Team"), (probe.owned_template, "Template"), (probe.owned_snapshot, "Snapshot"),
])
def test_unavailable_target_prevents_submit(monkeypatch, scenario, read_group):
    for key in ("OWNED_TEAM_ID", "TEMPLATE_IMAGE", "OWNED_SANDBOX_ID", "SNAPSHOT_NAME"):
        monkeypatch.setenv("SDK_ACCEPTANCE_" + key, "test")
    actions = []

    def reject(**_):
        actions.append(read_group + ".list")
        raise probe.CloudApiError(status_code=400, code="InvalidVersion")

    output = io.StringIO()
    calls = probe.Calls(SimpleNamespace(**{read_group: SimpleNamespace(list=reject)}), "sync", output)
    with pytest.raises(RuntimeError):
        asyncio.run(scenario(calls))
    assert actions == [read_group + ".list"]
    assert calls.failed and json.loads(output.getvalue())["code"] == "InvalidVersion"


def test_configured_template_is_read_even_when_no_items_are_listed(monkeypatch):
    monkeypatch.setenv("SDK_ACCEPTANCE_READ_TEAM_ID", "team")
    monkeypatch.setenv("SDK_ACCEPTANCE_READ_TEMPLATE_ID", "expected")
    seen = []

    async def call(method, **args):
        if args.get("stage") == "known-template-read":
            seen.append(method)
            assert args["team_id"] == "team" and args["template_id"] == "expected"
            row = SimpleNamespace(template_id="expected", team_id="team")
            args["check"](SimpleNamespace(template=row))
        return []

    asyncio.run(probe.reads(SimpleNamespace(call=call)))
    assert seen == ["Template.get_info"]


@pytest.mark.parametrize("direction", ["sync", "async"])
def test_all_reads_reaches_every_operation_when_service_rejects_version(monkeypatch, direction):
    monkeypatch.setenv("SDK_ACCEPTANCE_READ_TEAM_ID", "test-team")
    monkeypatch.setenv("SDK_ACCEPTANCE_READ_TEMPLATE_ID", "known-template")
    resources = ("Team", "Quota", "ApiKey", "Volume", "Snapshot", "Template", "Sandbox")
    received = []

    def rejected(name, **args):
        received.append((name, args))
        raise probe.CloudApiError(status_code=400, code="InvalidVersion",
                                  request_id="present" if name.endswith(".list") else probe.UNSET)

    def method(name):
        if direction == "sync":
            return lambda **args: rejected(name, **args)

        async def call(**args):
            return rejected(name, **args)
        return call

    prefix = "Async" if direction == "async" else ""
    client = SimpleNamespace(**{
        prefix + resource: SimpleNamespace(**{action: method(resource + "." + action)
                                              for action in ("list", "get_info")})
        for resource in resources
    })
    report = io.StringIO()
    calls = probe.Calls(client, direction, report)
    asyncio.run(probe.reads(calls, all_reads=True))
    assert len(received) == 14
    assert {name for name, _ in received} == {resource + "." + action for resource in resources
                                              for action in ("list", "get_info")}
    assert dict(received)["Template.get_info"] == {"template_id": "known-template", "team_id": "test-team"}
    assert calls.failed
    rows = list(map(json.loads, report.getvalue().splitlines()))
    assert len(rows) == 14
    for row in rows:
        assert (row["verdict"], row["http"], row["code"]) == ("CLOUD_ERROR", 400, "InvalidVersion")
        assert row["request_id_present"] == row["method"].endswith(".list")


def test_template_waits_for_ready_update_and_confirms_cleanup(monkeypatch):
    monkeypatch.setenv("SDK_ACCEPTANCE_OWNED_TEAM_ID", "team")
    monkeypatch.setenv("SDK_ACCEPTANCE_TEMPLATE_IMAGE", "test-image")
    items = []
    stages = []

    async def no_wait(_):
        pass

    async def call(method, *, stage="read", **args):
        stages.append((method, stage))
        if method == "Template.list":
            return list(items)
        if method == "Template.create":
            assert args["template_type"] == "default"
            items.append(SimpleNamespace(template_id="owned", name=args["name"], team_id=args["team_id"],
                template_type=probe.UNSET, status=SimpleNamespace(state="ready"),
                resource_tags=[SimpleNamespace(**v) for v in args["resource_tags"]],
                runtime_config=SimpleNamespace(memory_size=2048)))
            return SimpleNamespace(template=items[0])
        assert args["template_id"] == "owned"
        if method == "Template.update":
            items[0].status.state = "updating"
            return SimpleNamespace(template=items[0])
        if method == "Template.get_info":
            calls.absent = not items
            if stage == "check-update" and stages.count((method, stage)) == 2:
                items[0].status.state = "ready"
                items[0].runtime_config.memory_size = 3072
            return SimpleNamespace(template=items[0]) if items else None
        assert method == "Template.delete"
        items.clear()

    calls = SimpleNamespace(call=call)
    monkeypatch.setattr(probe.asyncio, "sleep", no_wait)
    asyncio.run(probe.owned_template(calls))
    assert stages[0] == ("Template.list", "preflight")
    assert stages.count(("Template.get_info", "check-update")) == 2
    assert not items and stages[-2:] == [
        ("Template.get_info", "confirm-delete"), ("Template.list", "confirm-delete-list"),
    ]
