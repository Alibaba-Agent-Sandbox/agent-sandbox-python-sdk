"""The release command must reject incomplete results even with a zero process exit."""
import json
from pathlib import Path
from runpy import run_path
from types import SimpleNamespace

import pytest

gate = SimpleNamespace(**run_path(str(Path(__file__).with_name("release.py"))))


def test_envd_coverage_and_teardown(tmp_path):
    control = dict(create=200, independent_get=200, delete=204, independent_final_get=404, envd_version="1",
                   workers={"preview-sync": 0, "preview-async": 0})
    path = tmp_path / "control.json"
    path.write_text(json.dumps(control))
    for mode, na in (("sync", {"H09"}), ("async", {"H07", "H08"})):
        methods = {f"D{i:02}": {"status": "PASS"} for i in range(1, 26)}
        for i in range(1, 11):
            name = f"H{i:02}"
            methods[name] = {"status": "N/A" if name in na else "PASS"}
        report = dict(mode=mode, envd_version="1", finished_utc="done", methods=methods)
        output = tmp_path / f"preview-{mode}.json"
        output.write_text(json.dumps(report))
    gate.check_data(tmp_path)
    path.write_text(json.dumps(dict(control, create=201, independent_final_get=200)))
    with pytest.raises(AssertionError):
        gate.check_data(tmp_path)
    path.write_text(json.dumps(dict(control, create=201)))
    gate.check_data(tmp_path)
    methods.pop("D25")
    output.write_text(json.dumps(report))
    with pytest.raises(AssertionError):
        gate.check_data(tmp_path)


def test_lifecycle_only_allows_unselected_fixtures():
    steps = {k: dict(status="PASS", http=204) for k in gate.LIFECYCLE}
    for state in ("running", "paused", "terminated"):
        steps["list_" + state].update(http=200, found=True, state=state)
    steps["independent_final_get"]["http"] = 404
    steps.update(append_mounts={"status": "NOT_RUN"}, allocate_l4_endpoint={"status": "NOT_RUN"})
    report = {"preflight": {"status": "PASS"}, "modes": {"explicit-sync": steps, "auto-async": steps}}
    gate.check_lifecycle(report, "lifecycle")
    for suite in ("mount", "l4"):
        with pytest.raises((AssertionError, KeyError)):
            gate.check_lifecycle(report, suite)
    steps["list_terminated"]["found"] = False
    with pytest.raises(AssertionError):
        gate.check_lifecycle(report, "lifecycle")


def test_git_checks_names_and_authentication():
    row = dict(mode="sync", suite="git", status="PASS", sandbox_deleted=True, metric_samples=1,
               git=list(gate.GIT), mcp_http_fixture=dict(old_token=401, current_token=200, bytes=16))
    gate.check_extended(row, "git", "sync")
    with pytest.raises(AssertionError):
        gate.check_extended(dict(row, git=list(gate.GIT - {"clone"}) + ["unknown"]), "git", "sync")
    row["mcp_http_fixture"]["old_token"] = 200
    with pytest.raises(AssertionError):
        gate.check_extended(row, "git", "sync")


def test_read_requires_all_lists():
    methods = """Team.list Team.get_info ApiKey.list ApiKey.get_info Template.list Template.get_info
                 Snapshot.list Volume.list Sandbox.list Quota.list""".split()
    rows = [dict(direction="async", method=k, verdict="PASS") for k in methods]
    gate.check_control(rows, "read", "async")
    for k in methods:
        with pytest.raises(AssertionError):
            gate.check_control([r for r in rows if r["method"] != k], "read", "async")


def test_keys_require_workload_and_cleanup():
    methods = ["Sandbox.list (empty Team)", "ApiKey.create", "Sandbox.list", "Sandbox.files (RAM lookup)",
               "Sandbox.kill (RAM lookup)", "Template.delete", "ApiKey.list", "ApiKey.update", "ApiKey.reset",
               "ApiKey.update", "ApiKey.delete"]
    operations = {"ApiKey.create", "ApiKey.update", "ApiKey.reset", "ApiKey.delete"}
    rows = [dict(mode="sync", method=k, observation="SDK return" if k in operations else "verified")
            for k in methods]
    rows.append(dict(mode="sync", method="Team.delete", observation="delete acknowledgement"))
    rows.append(dict(mode="sync", method="Team.delete", observation="Team detail 404 and exact-name list empty"))
    rows.append(dict(mode="sync", method="test", observation="complete"))
    gate.check_keys(rows, "sync")
    for index, event in enumerate(rows):
        if event["observation"] != "delete acknowledgement":
            with pytest.raises(AssertionError):
                gate.check_keys(rows[:index] + rows[index + 1:], "sync")


def test_selected_failures_are_retained_and_propagated(tmp_path, monkeypatch):
    output = tmp_path / "gate"
    monkeypatch.setattr(gate.sys, "argv", ["release.py", "--output", str(output), "domain"])
    for key in ("DOMAIN", "CERT_FILE", "KEY_FILE"):
        monkeypatch.setenv("SDK_TEST_ASYNC_" + key, "unused")
    result = SimpleNamespace(returncode=1, stdout='{"suite":"domain","status":"FAIL"}\n', stderr="private")
    monkeypatch.setattr(gate.subprocess, "run", lambda *args, **kwargs: result)
    assert gate.main() == 1
    summary = json.loads((output / "results.json").read_text())
    for mode in ("sync", "async"):
        assert summary["domain-" + mode].startswith("FAIL")
        assert (output / f"domain-{mode}.json").read_text().strip() == json.dumps(json.loads(result.stdout))


@pytest.mark.parametrize("suite", ["all", "keys"])
def test_key_operations_require_explicit_authorization(tmp_path, monkeypatch, suite):
    target = tmp_path / "denied"
    monkeypatch.setattr(gate.sys, "argv", ["release.py", "--output", str(target), suite])
    with pytest.raises(SystemExit) as exc:
        gate.main()
    assert exc.value.code == 2 and not target.exists()
