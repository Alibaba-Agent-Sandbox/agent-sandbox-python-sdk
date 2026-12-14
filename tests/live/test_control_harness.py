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


@pytest.mark.parametrize(("error", "failed", "verdict"), [
    (probe.PreviewUnsupportedError("GetVolume", "unsupported"), True, "PREVIEW_REFUSAL"),
    (probe.CloudApiError(status_code=404, code="VolumeNotFound"), False, "NEGATIVE_NOT_FOUND"),
    (probe.CloudApiError(status_code=404, code="UnknownAction"), True, "CLOUD_ERROR"),
])
def test_inventory_distinguishes_an_unsupported_method_from_an_absent_resource(error, failed, verdict):
    def get_info(**_):
        raise error

    report = io.StringIO()
    calls = probe.Calls(SimpleNamespace(Volume=SimpleNamespace(get_info=get_info)), "sync", report)
    asyncio.run(calls.call("Volume.get_info", stage="absent-fixture", want_missing=True,
                           team_id="owned", volume_id="test"))
    assert calls.failed is failed and json.loads(report.getvalue())["verdict"] == verdict


@pytest.mark.parametrize("mode", ["sync", "async"])
@pytest.mark.parametrize("case", ["found", "exhausted", "bad-status", "delete-check"])
def test_read_template_sample_follows_empty_pages_only_for_positive_reads(monkeypatch, mode, case):
    from agent_sandbox_sdk._pagination import AsyncCloudPaginator, CloudPaginator

    monkeypatch.setenv("SDK_ACCEPTANCE_READ_TEAM_ID", "team")
    cursors, details = [], []
    item = SimpleNamespace(template_id="sample", team_id="team")

    def read(args):
        token = args.get("next_token")
        cursors.append(token)
        assert args["max_results"] == 1
        rows = [item] if token == "second" and case == "found" else []
        status = 503 if case == "bad-status" and not token else 200
        return SimpleNamespace(templates=rows, next_token="second" if not token else None,
                               api_metadata=SimpleNamespace(status_code=status))

    async def read_async(args):
        return read(args)

    def listing(**params):
        args = dict(params, request_timeout=None, api_headers=None)
        if mode == "async":
            return AsyncCloudPaginator("templates", read_async, args)
        return CloudPaginator("templates", read, args)

    def detail(**params):
        details.append(params)
        return SimpleNamespace(template=item, api_metadata=SimpleNamespace(status_code=200))

    resource = SimpleNamespace(list=listing, get_info=detail)
    client = SimpleNamespace(**{("AsyncTemplate" if mode == "async" else "Template"): resource})
    report = io.StringIO()
    calls = probe.Calls(client, mode, report)
    call = calls.call

    async def templates_only(method, **kwargs):
        if method.startswith("Template."):
            return await call(method, **kwargs)

    calls.call = templates_only
    if case == "delete-check":
        assert asyncio.run(calls.call("Template.list", max_results=1, stage="confirm-delete-list")) == []
    else:
        asyncio.run(probe.reads(calls))
    assert cursors == ([None, "second"] if case in {"found", "exhausted"} else [None])
    assert calls.failed is (case in {"exhausted", "bad-status"})
    assert details == ([{"team_id": "team", "template_id": "sample"}] if case == "found" else [])
    rows = [json.loads(line) for line in report.getvalue().splitlines()]
    if case == "found":
        assert [(r["method"], r["verdict"]) for r in rows] == [
            ("Template.list", "EMPTY_PAGE"), ("Template.list", "PASS"), ("Template.get_info", "PASS")]
    if case == "bad-status":
        assert rows[0]["http"] == 503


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
            owned.append(SimpleNamespace(name=args["name"], team_id="team", template_type=probe.UNSET,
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


@pytest.mark.parametrize("selector", [{"snapshot_id": "4f83a406-d483-47bc-b664-a93852ee7c46"},
                                      {"snapshot_name": "my-team/test-snap"}], ids=["by-id", "by-name"])
@pytest.mark.parametrize("case,code", [
    ("matched-bytes", probe.UNSET), ("matched-bytes", "404"), ("matched-bytes", 404),
    ("matched-bytes", "SandboxNotFound"), ("different-bytes", ""), ("lost-receipt", None),
    ("key-lookup", "ApiKeyNotFound"), ("key-lookup", "InvalidAction"),
])
def test_snapshot_restore_requires_preserved_bytes_and_releases_only_its_copy(case, code, selector):
    active, deleted = {}, []
    meta = SimpleNamespace(status_code=201, request_id="restore-request")

    def detail(sandbox_id, *, team_id):
        if sandbox_id not in active:
            raise probe.CloudApiError(status_code=404, code=code)
        return SimpleNamespace(sandbox_id=sandbox_id, metadata=active[sandbox_id])

    def create(**kwargs):
        assert {name: value for name, value in kwargs.items() if name.startswith("snapshot_")} == selector
        active["copy"] = kwargs["metadata"]
        if case == "lost-receipt":
            raise TimeoutError("test lost response")
        files = SimpleNamespace(read=lambda *args, **opts: bytearray(b"different" if case == "different-bytes" else b"file\x00"))
        return SimpleNamespace(sandbox_id="copy", files=files, result=SimpleNamespace(api_metadata=meta))

    def listing(**_):
        class Page:
            has_next = True

            def next_items(self):
                self.has_next = False
                return [detail(sid, team_id="team") for sid in active]
        return Page()

    def kill(sandbox_id, *, team_id):
        assert sandbox_id == "copy" and team_id == "team"
        deleted.append(sandbox_id)
        del active[sandbox_id]
        return SimpleNamespace(api_metadata=SimpleNamespace(status_code=204))

    active["source"] = {"owner": "caller"}
    sandbox = SimpleNamespace(create=create, get_info=detail, list=listing, kill=kill)
    teams = SimpleNamespace(get_info=lambda team: SimpleNamespace(team=SimpleNamespace(name="my-team")))
    report = io.StringIO()
    calls = probe.Calls(SimpleNamespace(Team=teams, Sandbox=sandbox), "sync", report)
    workflow = probe.verify_restored_file(calls, "team", "source", selector, "/tmp/file", b"file\x00")
    if case == "key-lookup":
        with pytest.raises(probe.CloudApiError) as caught:
            asyncio.run(workflow)
        assert caught.value.code == code
        assert "deleted-restored-copy" not in report.getvalue()
    elif case == "matched-bytes":
        assert asyncio.run(workflow) == "copy"
        accepted, removed = map(json.loads, report.getvalue().splitlines())
        assert accepted["separate_instance"] and accepted["request_id_returned"]
        assert accepted["selector"] == removed["selector"] == next(iter(selector))
    else:
        with pytest.raises(TimeoutError if case == "lost-receipt" else AssertionError):
            asyncio.run(workflow)
        assert '"separate_instance"' not in report.getvalue()
    assert deleted == ["copy"] and active == {"source": {"owner": "caller"}}
