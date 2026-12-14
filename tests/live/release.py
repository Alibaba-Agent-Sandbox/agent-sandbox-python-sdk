"""Run selected preview cloud suites against the installed wheel. See tests/README.md."""
import argparse
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
MODES = ("sync", "async")
EXTENDED = ("reads", "build", "git", "volume", "group", "domain")
SUITES = ("control", "snapshot", "keys", "profiles", "data", "lifecycle", "mount", "l4", *EXTENDED)
GIT = set("""
init configure_user set_config get_config status add commit remote_add remote_get push
create_branch branches reset restore clone pull checkout_branch delete_branch dangerously_authenticate
""".split())
LIFECYCLE = """
create get_info list_running envd_health commands_run update_timeout update_timeout_readback
file_inputs_before_pause pause get_after_pause list_paused connect get_after_connect
envd_health_after_connect commands_after_connect file_inputs_after_connect pause_memory_false
get_after_pause_memory_false connect_after_pause_memory_false running_before_mutations
health_before_mutations egress_before update_network restore_network egress_restriction_observed
egress_restoration_observed network_effect kill get_after_kill list_terminated independent_final_get
""".split()


def check_lifecycle(report, suite):
    assert report["preflight"]["status"] == "PASS" and "error" not in report
    expected = set(LIFECYCLE)
    if suite == "mount":
        expected.add("append_mounts")
    if suite == "l4":
        expected.update(["allocate_l4_endpoint", "l4_listener_setup", "l4_private_tcp"])
    for mode in ("explicit-sync", "auto-async"):
        rows = report["modes"][mode]
        for name in expected:
            assert rows[name]["status"] == "PASS", name
        for name, row in rows.items():
            if name not in expected and name in ("allocate_l4_endpoint", "append_mounts"):
                assert row["status"] == "NOT_RUN"
            else:
                assert row["status"] == "PASS", name
        for state in ("running", "paused", "terminated"):
            item = rows["list_" + state]
            assert item["found"] and item["state"] == state and item["http"] == 200
        assert rows["independent_final_get"]["http"] == 404
        for name in ("update_timeout", "update_network", "restore_network", "kill"):
            assert rows[name]["http"] == 204
        if suite == "mount":
            assert rows["append_mounts"]["mounted_bytes_match"] and rows["append_mounts"]["request_id_present"]
        if suite == "l4":
            assert rows["l4_private_tcp"]["matched_test_listener"]


def check_data(root):
    control = json.loads((root / "control.json").read_text())
    assert "error" not in control and control["workers"] == {"preview-sync": 0, "preview-async": 0}
    assert control["create"] in (200, 201)
    assert [control[k] for k in ("independent_get", "delete", "independent_final_get")] == [200, 204, 404]
    for mode, na in (("sync", {"H09"}), ("async", {"H07", "H08"})):
        data = json.loads((root / f"preview-{mode}.json").read_text())
        assert data["mode"] == mode and data["finished_utc"] and data["envd_version"] == control["envd_version"]
        expected = {f"{kind}{n:02}" for kind, count in [("D", 25), ("H", 10)] for n in range(1, count + 1)}
        assert data["methods"].keys() == expected
        for key in expected:
            assert data["methods"][key]["status"] == ("N/A" if key in na else "PASS"), key


def check_control(rows, group, mode):
    assert rows and all(r["direction"] == mode and r["verdict"] in (
        "PASS", "EMPTY_PAGE", "STILL_PRESENT", "CONFIRMED_ABSENT", "NEGATIVE_NOT_FOUND") for r in rows)
    passed = {r["method"] for r in rows if r["verdict"] == "PASS"}
    if group == "read":
        assert {"Team.list", "Team.get_info", "ApiKey.list", "ApiKey.get_info", "Template.list", "Template.get_info"} <= passed
        lists = {r["method"] for r in rows if r["verdict"] in ("PASS", "EMPTY_PAGE")}
        assert {"Volume.list", "Snapshot.list", "Quota.list", "Sandbox.list"} <= lists
        return
    updates = {r["method"] for r in rows if r["stage"] in ("read-updated", "check-update") and r["verdict"] == "PASS"}
    if group == "Team":
        assert {"Team.get_info", "Quota.get_info"} <= updates
    elif group == "Template":
        assert "Template.get_info" in updates
    needed = {"create", "get_info", "delete"}
    if group != "Snapshot":
        needed.add("update")
    if group != "Team":
        needed.add("list")
    assert {group + "." + key for key in needed} <= passed
    removed = {r["method"] for r in rows if r["stage"] == "confirm-delete" and
               r["verdict"] == "CONFIRMED_ABSENT" and r["http"] == 404}
    assert group + ".get_info" in removed
    assert rows[-1]["method"] == group + ".list" and rows[-1]["verdict"] == "EMPTY_PAGE"
    if group == "Team":
        assert {"Quota.list", "Quota.update", "Quota.get_info", "Quota.delete"} <= passed
        assert "Quota.get_info" in removed
    if group == "Snapshot":
        for action in ("Sandbox.create", "Sandbox.kill"):
            assert {r["selector"] for r in rows if r["method"] == action and r["verdict"] == "PASS"} == {
                "snapshot_id", "snapshot_name"}


def check_extended(row, suite, mode):
    assert (row["suite"], row["mode"], row["status"]) == (suite, mode, "PASS")
    if suite == "git":
        assert set(row["git"]) == GIT and row["sandbox_deleted"] and row["metric_samples"] > 0
        assert row["mcp_http_fixture"]["bytes"] > 0
        assert row["mcp_http_fixture"]["old_token"] == 401 and row["mcp_http_fixture"]["current_token"] == 200
    elif suite == "build":
        for name in ("build", "build_in_background"):
            assert row[name]["deleted"] and row[name]["logs"] > 0 and row[name]["statuses"][-1] == "ready"
        assert row["build"]["tag_visible"] and row["build"]["tag_removed"] and row["build"]["discovered"]
    else:
        fields = {"reads": "metric_results usage_groups available alias_controls", "volume": "listed_by_name_and_id volume_deleted",
                  "domain": "listed updated domain_deleted", "group": "moved team_deleted"}
        assert all(row[key] for key in fields[suite].split())


def check_keys(events, mode):
    assert events[-1]["observation"] == "complete" and all(e["mode"] == mode for e in events)
    returns = [e["method"] for e in events if e["observation"] == "SDK return"]
    assert returns == ["ApiKey.create", "ApiKey.update", "ApiKey.reset", "ApiKey.update", "ApiKey.delete"]
    methods = {e["method"] for e in events}
    assert {"Sandbox.list (empty Team)", "Sandbox.list", "ApiKey.list", "Sandbox.files (RAM lookup)",
            "Sandbox.kill (RAM lookup)", "Template.delete"} <= methods
    assert any(e["method"] == "Team.delete" and e["observation"] in (
        "Team detail 404 and exact-name list empty", "detail 404 and exact-name list empty before retry"
    ) for e in events)


def run(root, suite, mode, region):
    path = root / (suite + ("-" + mode if mode else ""))
    env = os.environ.copy()
    endpoint = f"sandbox.{region}.aliyuncs.com"
    if suite not in ("domain", "keys"):
        assert env["SANDBOX_ENDPOINT"] == endpoint
    if suite in ("control", "snapshot", "lifecycle", "l4", "mount", "volume"):
        env["SDK_ACCEPTANCE_READ_TEAM_ID"] = env["SDK_ACCEPTANCE_OWNED_TEAM_ID"] = env["SANDBOX_TEAM_ID"]
    if suite in ("control", "data", "lifecycle", "l4", "mount"):
        env["SDK_ACCEPTANCE_READ_TEMPLATE_ID"] = env["SANDBOX_TEMPLATE_ID"]
    if suite in ("profiles", "data"):
        domain = region + ".e2b.fc.aliyuncs.com"
        env.update(E2B_DOMAIN=domain, E2B_API_URL="https://api." + domain, SANDBOX_POP_ENDPOINT=endpoint)
        if suite == "profiles" and env.get("E2B_API_KEY"):
            env["SANDBOX_API_KEY"] = env["E2B_API_KEY"]

    def invoke(script, *args, allowed=(0,), output=None):
        command = [sys.executable, "-I", *([script] if script == "-m" else [HERE / script]), *args]
        process = subprocess.run(command, env=env, capture_output=True, text=True)
        if output is not None:
            # These drivers emit one sanitized JSON record per line. Never copy stderr.
            rows = [json.loads(line) for line in process.stdout.splitlines()]
            output.write_text("".join(json.dumps(row) + "\n" for row in rows))
        if process.returncode not in allowed:
            raise RuntimeError(script, process.returncode)
        return process.stdout

    def control(group, *options):
        report = Path(str(path) + "-" + group + ".jsonl")
        invoke("control.py", "--endpoint", endpoint, "--direction", mode, "--report", report, *options)
        check_control([json.loads(line) for line in report.read_text().splitlines()], group, mode)

    if suite == "control":
        control("read")
        control("Team", "--owned-team")
        control("Template", "--owned-template")
    elif suite == "snapshot":
        from agent_sandbox_sdk import AgentSandbox, CloudApiError, UNSET
        client = AgentSandbox(endpoint=endpoint, api_key=env["E2B_API_KEY"], api_key_team_id=env["SANDBOX_TEAM_ID"])
        team = env["SANDBOX_TEAM_ID"]
        marker = "sdk-" + secrets.token_hex(9)
        source = client.Sandbox.create(team_id=team, template_id=env["SANDBOX_TEMPLATE_ID"],
                                       metadata={"sdkAcceptance": marker}, timeout=900, network={"allow_public_traffic": False})
        try:
            assert source.get_info().metadata["sdkAcceptance"] == marker
            env.update(SDK_ACCEPTANCE_OWNED_SANDBOX_ID=source.sandbox_id, SDK_ACCEPTANCE_SNAPSHOT_NAME=marker)
            filename = "/tmp/" + marker
            source.files.write(filename, b"snapshot\x00" + secrets.token_bytes(16))
            control("Snapshot", "--owned-snapshot", "--restore-file", filename)
        finally:
            assert source.get_info().metadata["sdkAcceptance"] == marker
            source.kill()
            try:
                client.Sandbox.get_info(source.sandbox_id, team_id=team)
            except CloudApiError as exc:
                if exc.status_code != 404 or exc.code not in (UNSET, None, "", 404, "404", "SandboxNotFound"):
                    raise
            else:
                raise AssertionError("snapshot source still present")
    elif suite == "keys":
        report = path.with_suffix(".jsonl")
        invoke("team_keys.py", "--region", region, "--direction", mode, "--workload", "gen2",
               "--confirm-long-lived-key-changes", "--report", report)
        events = [json.loads(line) for line in report.read_text().splitlines()]
        check_keys(events, mode)
    elif suite == "profiles":
        env.pop("PYTEST_ADDOPTS", None)
        report = path.with_suffix(".xml")
        env["SDK_LIVE_TEMPLATE_PROFILES"] = "1"
        invoke("-m", "pytest", "-q", str(HERE / "test_template_profiles_service.py") + "::test_hosted_template_profiles",
               "--junitxml", report)
        cases = ElementTree.parse(report).findall(".//testcase")
        assert len(cases) == 2 and all(not list(case) for case in cases)
        assert {case.get("name") for case in cases} == {f"test_hosted_template_profiles[{m}]" for m in MODES}
    elif suite == "data":
        invoke("envd_current.py", "--output-dir", path)
        check_data(path)
    elif suite in ("lifecycle", "l4", "mount"):
        if suite == "l4":
            assert json.loads(env["SDK_ACCEPTANCE_L4_INGRESS_VPC"])
        if suite == "mount":
            assert all(env["SDK_ACCEPTANCE_MOUNT_" + k] for k in ("VOLUME", "FILE", "SHA256"))
        if suite != "l4":
            env.pop("SDK_ACCEPTANCE_L4_INGRESS_VPC", None)
        if suite != "mount":
            env.pop("SDK_ACCEPTANCE_MOUNT_VOLUME", None)
        report = path.with_suffix(".json")
        # The driver also inventories fixtures for the other, separately run groups.
        invoke("preview_sandbox.py", "--region", region, "--output", report, allowed=(0, 2))
        check_lifecycle(json.loads(report.read_text()), suite)
    else:
        if suite == "domain" and mode == "async":
            for key in ("DOMAIN", "CERT_FILE", "KEY_FILE"):
                env["SDK_TEST_" + key] = env["SDK_TEST_ASYNC_" + key]
        if suite == "volume":
            out = invoke("volume.py", "--endpoint", endpoint, "--direction", mode, output=path.with_suffix(".jsonl"))
            events = [json.loads(line) for line in out.splitlines()]
            assert {e["method"] for e in events} == {"Volume." + x for x in ("create", "get_info", "list", "update", "delete")}
            assert all(e["direction"] == mode and e["http"] in (200, 201, 204) for e in events)
        out = invoke("extended.py", "--mode", mode, "--suite", suite, output=path.with_suffix(".json"))
        row = json.loads(out)
        check_extended(row, suite, mode)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--region", default="cn-hangzhou")
    parser.add_argument("--confirm-long-lived-key-changes", action="store_true")
    parser.add_argument("suites", nargs="+", choices=["all", *SUITES])
    args = parser.parse_args()
    suites = SUITES if "all" in args.suites else list(dict.fromkeys(args.suites))
    if not __debug__:
        parser.error("run without Python optimization")
    if "keys" in suites and not args.confirm_long_lived_key_changes:
        parser.error("issuing and rotating disposable Team keys requires explicit authorization")
    args.output.mkdir(exist_ok=False, parents=True)
    results = {}
    for suite in suites:
        for mode in (("",) if suite in ("data", "profiles", "lifecycle", "mount", "l4") else MODES):
            name = suite + ("-" + mode if mode else "")
            try:
                run(args.output, suite, mode, args.region)
                outcome = "PASS"
            except Exception as exc:
                outcome = "FAIL " + type(exc).__name__
                if isinstance(exc, RuntimeError) and len(exc.args) == 2 and isinstance(exc.args[1], int):
                    outcome += f" ({exc.args[0]} exit {exc.args[1]})"
            results[name] = outcome
            print(name, outcome, flush=True)
            (args.output / "results.json").write_text(json.dumps(results, indent=2) + "\n")
    return int(any(value != "PASS" for value in results.values()))


if __name__ == "__main__":
    sys.exit(main())
