"""Exercise preview's public Sandbox lifecycle against the current Express gateway.

Requires the official POP credential chain, SDK_ACCEPTANCE_READ_TEAM_ID and
SDK_ACCEPTANCE_READ_TEMPLATE_ID for a ready second-generation template, plus
E2B_API_KEY from that Team. The latter also provides an
independent cleanup path. Only uniquely marked Sandboxes created here are owned.
Run with --output followed by a new report filename. Each mode creates one
short-lived private Sandbox. To exercise the private TCP endpoint, run from a
host in the ingress VPC and supply SDK_ACCEPTANCE_L4_INGRESS_VPC as a JSON object
with vpc_id, v_switch_ids and security_group_id. No API keys are created or changed.
"""
import argparse
import asyncio
import base64
from hashlib import sha256
from hmac import compare_digest
import inspect
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import socket
import ssl
import sys
from tempfile import TemporaryDirectory
import time
from urllib.parse import quote

import httpx
from packaging.version import Version

from agent_sandbox_sdk import UNSET, AgentSandbox, CloudApiError, FileContent, __version__, models
from agent_sandbox_sdk._preview_keys import PreviewTeamKeys


def require(value, condition):
    if not value:
        raise AssertionError(condition)


async def resolve(value):
    return await value if inspect.isawaitable(value) else value


def safe_error(error):
    fields = {"error": type(error).__name__}
    if isinstance(error, CloudApiError):
        fields["request_id_present"] = isinstance(error.request_id, str) and bool(error.request_id.strip())
    status = getattr(error, "status_code", None)
    if isinstance(status, int):
        fields["http"] = status
    code = getattr(error, "code", None)
    if isinstance(code, int) or isinstance(code, str) and re.fullmatch(r"[A-Za-z0-9._-]{1,64}", code):
        fields["code"] = code
    # Whitelist reason categories. Service text can echo the real instance,
    # Team, or other request inputs and must never be copied into the report.
    message = getattr(error, "message", "")
    if isinstance(message, str):
        for phrase, category in (("ingress vpc is not enabled", "ingress_vpc_not_enabled"),
                                 ("storage mount client is missing", "missing_storage_client"),
                                 ("sandbox must be running", "sandbox_not_running"),
                                 ("sandbox is not running", "sandbox_not_running"),
                                 ("sandbox is not in running state", "sandbox_not_running"),
                                 ("whitelist", "allowlist"), ("allowlist", "allowlist"),
                                 ("memory=false", "memory_false"), ("microvm", "microvm"),
                                 ("micro-sandbox", "micro_sandbox"), ("not support", "unsupported")):
            if phrase in message.lower():
                fields["reason_category"] = category
                break
    path = getattr(error, "field_path", None)
    if isinstance(path, str) and re.fullmatch(r"[\w.$\[\]]{1,80}", path):
        fields["field_path"] = path
    if isinstance(error, AssertionError) and error.args and error.args[0] in ASSERTIONS:
        fields["check"] = error.args[0]
    return fields


ASSERTIONS = {"Team key match", "current bound handle", "owned identity and metadata", "running detail",
              "list state and ownership", "list search exhausted", "envd ready", "command output",
              "current empty mutation result", "egress policy effect", "egress baseline", "timeout reflected",
              "paused detail", "reconnected handle", "own resource cleanup", "mount receipt", "mounted file contents",
              "owned ready template", "assigned TCP endpoint", "private TCP response", "file contents after reconnect",
              "file write result", "stopped instance", "mount source identity", "running and healthy mount source"}


def validate_team(client, team, reference):
    resolver = PreviewTeamKeys(client)
    page_number = 1
    seen = set()
    while True:
        page = resolver.list_keys(team, page_number=page_number)
        require(page["pageNumber"] == page_number, "Team key match")
        keys = page["apiKeys"]
        for item in keys:
            key_id = item.get("apiKeyID")
            require(item.get("teamID") == team and key_id and key_id not in seen, "Team key match")
            seen.add(key_id)
            detail = resolver.describe_key(team, key_id)
            require(detail.get("teamID") == team and detail.get("apiKeyID") == key_id, "Team key match")
            value = detail.get("apiKeyValue")
            if detail.get("status") == "active" and isinstance(value, str) and compare_digest(value, reference):
                return
        if not keys or len(seen) >= page["total"]:
            break
        page_number += 1
    raise AssertionError("Team key match")


class Checks:
    def __init__(self, results, persist):
        self.results = results
        self.persist = persist

    def record(self, name, status, **evidence):
        self.results[name] = {"status": status, **evidence}
        self.persist()

    async def run(self, name, call, check=None):
        try:
            value = await resolve(call())
            evidence = check(value) if check else None
            self.record(name, "PASS", **(evidence or {}))
            return value
        except Exception as exc:
            self.record(name, "FAIL", **safe_error(exc))
            return None


def accepted(value):
    require(isinstance(value, models.OperationSuccessResult), "current empty mutation result")
    if value.api_metadata.status_code == 204:
        require(value == {}, "current empty mutation result")
    return {"type": type(value).__name__, "fields": sorted(value), "http": value.api_metadata.status_code}


def updated(value):
    require(isinstance(value, models.SandboxInfo), "current empty mutation result")
    return {"http": value.api_metadata.status_code}


def find_marker(control, marker):
    candidates = set()
    for state in ("running", "paused", "snapshotting", "snapshot_failed", "terminated"):
        params = {"state": state, "limit": "100"}
        seen = set()
        while True:
            page = control.get("/v2/sandboxes", params=params)
            page.raise_for_status()
            for item in page.json():
                if (item.get("metadata") or {}).get("sdkAcceptance") == marker["sdkAcceptance"]:
                    sid = item.get("sandboxID")
                    if isinstance(sid, str) and re.fullmatch(r"[A-Za-z0-9-]+", sid):
                        candidates.add(sid)
            cursor = page.headers.get("x-next-token")
            if not cursor:
                break
            if cursor in seen:
                raise RuntimeError("repeated cleanup list cursor")
            seen.add(cursor)
            params["nextToken"] = cursor
    return candidates


# Sample from inside the owned guest throughout the network change. The test
# retrieves the file after restoring egress, so a lost envd stream cannot be
# counted as an application-level denial. Each sample uses a fresh IPv4 TLS
# connection to the same public URL and carries no credentials.
EGRESS_RECORDER = """import json, subprocess, sys, time
with open(sys.argv[1], 'x', buffering=1) as log:
    deadline = time.monotonic() + 85
    while time.monotonic() < deadline:
        started = time.monotonic()
        try:
            probe = subprocess.run(
                ['curl', '-4', '--silent', '--max-time', '4', '--output', '/dev/null',
                 '--write-out', '%{http_code}', 'https://www.aliyun.com/robots.txt'],
                capture_output=True, text=True, timeout=6,
            )
            result = ('curl_' + str(probe.returncode)) if probe.returncode else ('http_' + probe.stdout)
        except subprocess.TimeoutExpired:
            result = 'client_deadline'
        print(json.dumps([started, time.monotonic(), result]), file=log)
        time.sleep(1)
"""


def samples_in_window(samples, calibration, begin, end):
    # The guest clock was read sometime between the local send and receipt.
    # Accept a sample only when its entire request lies inside the phase for
    # every possible clock offset in that range.
    sent, guest, received = calibration
    return [result for start, finish, result in samples
            if start + (sent - guest) >= begin and finish + (received - guest) <= end]


async def verify_egress(sb, steps):
    directory = "/tmp/preview-egress-" + secrets.token_hex(8)
    await resolve(sb.files.make_dir(directory))
    script, log = directory + "/probe.py", directory + "/samples.jsonl"
    await resolve(sb.files.write(script, EGRESS_RECORDER))
    launch = "nohup " + shlex.join(["python3", script, log]) + " </dev/null >/dev/null 2>&1 &"
    clock = shlex.join(["python3", "-c", "import time; print(time.monotonic())"])
    sent = time.monotonic()
    response = await resolve(sb.commands.run(launch + "\n" + clock, timeout=12, request_timeout=15))
    calibration = (sent, float(response.stdout.strip()), time.monotonic())

    async def read_samples():
        text = await resolve(sb.files.read(log, request_timeout=7))
        return [json.loads(line) for line in text.splitlines(keepends=True) if line.endswith("\n")]

    def successful(outcomes):
        return any(item.startswith("http_2") for item in outcomes)

    # A local command timeout, an absent curl binary, or an inaccessible URL
    # fails this baseline before we apply a network policy.
    for _ in range(10):
        await asyncio.sleep(1)
        samples = await read_samples()
        baseline = samples_in_window(samples, calibration, sent, time.monotonic())
        if successful(baseline):
            break
    steps.record("egress_before", "PASS" if successful(baseline) else "FAIL", observations=baseline)
    require(successful(baseline), "egress baseline")
    try:
        disabled = await steps.run("update_network", lambda: sb.update(network={"allow_internet_access": False}), updated)
        deny_start = time.monotonic()
        if disabled is not None:
            await asyncio.sleep(18)
    finally:
        deny_end = time.monotonic()
        restored = await steps.run("restore_network", lambda: sb.update(network={"allow_internet_access": True}), updated)
        restore_start = time.monotonic()
    require(disabled is not None and restored is not None, "current empty mutation result")

    # After restore, allow the same path to settle and read the guest's own
    # log. A transient failure to retrieve it does not change its observations.
    restored_outcomes = []
    for _ in range(12):
        await asyncio.sleep(1)
        try:
            samples = await read_samples()
        except Exception as error:
            steps.record("egress_observer_read", "ERROR", **safe_error(error))
            continue
        restored_outcomes = samples_in_window(samples, calibration, restore_start, time.monotonic())
        if successful(restored_outcomes):
            break
    denied = samples_in_window(samples, calibration, deny_start, deny_end)
    # curl 6 = cannot resolve, 7 = cannot connect, 28 = request timeout.
    blocked = len(denied) >= 2 and all(result in {"curl_6", "curl_7", "curl_28"} for result in denied[-2:])
    steps.record("egress_restriction_observed", "PASS" if blocked else "FAIL", observations=denied)
    steps.record("egress_restoration_observed", "PASS" if successful(restored_outcomes) else "FAIL",
                 observations=restored_outcomes)
    require(blocked, "egress policy effect")
    require(successful(restored_outcomes), "egress baseline")


async def verify_l4(sb, steps):
    # An application marker distinguishes this sandbox's listener from any other route.
    marker = secrets.token_hex(16)
    internal_port = 18081
    script = (
        "import socket,sys\n"
        "with socket.socket() as listener:\n"
        " listener.bind(('', int(sys.argv[1])))\n"
        " listener.listen(1)\n"
        " listener.settimeout(35)\n"
        " conn, _ = listener.accept()\n"
        " with conn: conn.sendall(sys.argv[2].encode() + b'\\n')\n"
    )
    def endpoint_info(endpoint):
        require(isinstance(endpoint, models.L4EndpointInfo) and endpoint.host and 1 <= endpoint.port <= 65535
                and endpoint.internal_port == internal_port and endpoint.protocol == "tcp", "assigned TCP endpoint")
        return {"type": type(endpoint).__name__, "http": endpoint.api_metadata.status_code,
                "internal_port": endpoint.internal_port, "port": endpoint.port, "protocol": endpoint.protocol}

    endpoint = await steps.run("allocate_l4_endpoint", lambda: sb.allocate_l4_endpoint(internal_port=internal_port),
                               endpoint_info)
    if endpoint is not None:
        listener = await steps.run("l4_listener_setup", lambda: sb.commands.run(
            shlex.join(["python3", "-c", script, str(internal_port), marker]), background=True, timeout=45,
        ))
        if listener is None:
            steps.record("l4_private_tcp", "NOT_RUN", reason="test listener did not start")
            return
        def read_marker():
            deadline = time.monotonic() + 10
            while True:
                try:
                    with socket.create_connection((endpoint.host, endpoint.port), timeout=5) as connection:
                        with connection.makefile("rb") as stream:
                            require(stream.readline(65) == (marker + "\n").encode(), "private TCP response")
                    break
                except ConnectionRefusedError:
                    if time.monotonic() >= deadline:
                        raise
                    time.sleep(0.25)
            return {"matched_test_listener": True}
        await steps.run("l4_private_tcp", read_marker, lambda value: value)


async def check_named_volume(sb, volume_name, relative_file, expected_sha256):
    """Use a read-only fixture volume containing a known file on this test instance."""
    if not relative_file or relative_file.startswith("/") or any(
        component in {"", ".", ".."} for component in relative_file.split("/")
    ):
        raise ValueError("expected a relative file within the volume")
    if not re.fullmatch(r"[0-9a-f]{64}", expected_sha256):
        raise ValueError("expected a SHA-256 digest")
    # Check the current instance and its envd after the last resume.
    deadline = time.monotonic() + 45
    while True:
        source = await resolve(sb.get_info(request_timeout=8))
        require(source.sandbox_id == sb.sandbox_id, "mount source identity")
        if source.state == "running" and await resolve(sb.is_running(request_timeout=6)):
            break
        require(time.monotonic() < deadline, "running and healthy mount source")
        await asyncio.sleep(2)
    mount_path = "/mnt/sdk-volume-" + secrets.token_hex(8)
    receipt = await resolve(sb.append_mounts(named_volume_mounts=[{"name": volume_name, "path": mount_path}]))
    require(200 <= receipt.api_metadata.status_code < 300, "mount receipt")
    path = mount_path + "/" + relative_file
    for delay in (0, 1, 2, 4, 8, 12):
        if delay:
            await asyncio.sleep(delay)
        if await resolve(sb.files.exists(path, request_timeout=10)):
            break
    data = await resolve(sb.files.read(path, format="bytes", request_timeout=15))
    require(sha256(bytes(data)).hexdigest() == expected_sha256, "mounted file contents")
    return {"http": receipt.api_metadata.status_code,
            "request_id_present": isinstance(receipt.request_id, str) and bool(receipt.request_id.strip()),
            "source_state_before_append": source.state, "envd_healthy_before_append": True,
            "mounted_bytes_match": True}


async def scenario(mode, pop, team, template, ingress_vpc, ref_key, raw, steps, current_info):
    family = "explicit" if mode == "explicit-sync" else "auto"
    client = AgentSandbox(endpoint=pop, request_timeout=25, **(
        {"api_key": ref_key, "api_key_team_id": team} if family == "explicit" else {}
    ))
    cls = client.Sandbox if family == "explicit" else client.AsyncSandbox
    marker = {"sdkAcceptance": secrets.token_hex(16)}
    volume = os.environ.get("SDK_ACCEPTANCE_MOUNT_VOLUME")
    create_metadata = marker.copy()
    if volume and (role := os.environ.get("SDK_ACCEPTANCE_MOUNT_ROLE_ARN")):
        create_metadata["fc.sandbox.auth.role"] = role
    sid = None
    owned = False
    definitely_rejected = False

    def matches(metadata):
        return isinstance(metadata, dict) and metadata.get("sdkAcceptance") == marker["sdkAcceptance"]

    file_prefix = "/tmp/sdk-input-" + marker["sdkAcceptance"]
    contents = b"sandbox file\x00\xff\n"

    async def write_files():
        async def write(kind, source):
            path = file_prefix + "-" + kind
            result = await resolve(sb.files.write(path, source, request_timeout=12))
            require(result.path == path, "file write result")

        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.bin"
            path.write_bytes(contents)
            await write("path", FileContent.from_path(path))
            await write("base64", FileContent.from_base64(base64.b64encode(contents)))
            with FileContent.open(path) as stream:
                await write("stream", stream)
        return {"source_bytes": repr(contents), "inputs": ["from_path", "from_base64", "open"]}

    async def read_files(connected):
        values = {}
        for kind in ("path", "base64", "stream"):
            result = await resolve(connected.files.read(file_prefix + "-" + kind, format="bytes", request_timeout=12))
            require(bytes(result) == contents, "file contents after reconnect")
            values[kind] = repr(bytes(result))
        return values

    async def list_state(state):
        deadline = time.monotonic() + 60
        attempts = pages = 0
        while True:
            attempts += 1
            pager = cls.list(team_id=team, state=[state], metadata=marker, max_results=100)
            while pager.has_next:
                pages += 1
                for row in await resolve(pager.next_items()):
                    if row.sandbox_id == sid:
                        require(isinstance(row, current_info) and row.state == state and matches(row.metadata),
                                "list state and ownership")
                        return {"http": pager.last_metadata.status_code, "state": row.state, "attempts": attempts,
                                "found": True, "pages": pages}
                # A new terminal record can appear ahead of the current cursor.
                # Refresh the unique marker query instead of traversing older history.
                if state == "terminated" or time.monotonic() >= deadline:
                    break
            if time.monotonic() >= deadline:
                if state == "terminated":
                    return {"http": pager.last_metadata.status_code, "found": False, "attempts": attempts,
                            "pages": pages, "has_more": pager.has_next}
                raise AssertionError("list search exhausted")
            await asyncio.sleep(2)

    def detail(info, state):
        require(isinstance(info, current_info) and info.sandbox_id == sid and matches(info.metadata),
                "owned identity and metadata")
        require(info.state == state, "running detail" if state == "running" else "paused detail")
        return {"http": info.api_metadata.status_code, "state": info.state}

    async def await_detail(state, seconds):
        deadline = time.monotonic() + seconds
        while True:
            info = await resolve(sb.get_info())
            if info.state == state or time.monotonic() >= deadline:
                return detail(info, state)
            await asyncio.sleep(2)

    async def readiness():
        deadline = time.monotonic() + 30
        while not await resolve(sb.is_running(request_timeout=6)):
            require(time.monotonic() < deadline, "envd ready")
            await asyncio.sleep(2)
        return {"health": "ready"}

    async def ended():
        try:
            info = await resolve(cls.get_info(sid, team_id=team))
        except CloudApiError as exc:
            if exc.status_code != 404 or exc.code not in (UNSET, None, "", 404, "404", "SandboxNotFound"):
                raise
            return {"http": exc.status_code}
        require(info.sandbox_id == sid and info.state == "terminated", "stopped instance")
        return {"http": info.api_metadata.status_code, "state": info.state}

    def raw_detail():
        response = raw.get("/sandboxes/" + quote(sid, safe=""))
        response.raise_for_status()
        data = response.json()
        require(data.get("sandboxID") == sid and matches(data.get("metadata")), "owned identity and metadata")
        return data

    try:
        try:
            sb = await resolve(cls.create(
                team_id=team, template_id=template, timeout=355, metadata=create_metadata,
                network={"allow_public_traffic": False},
                **({"ingress_vpc_config": ingress_vpc} if ingress_vpc else {}),
            ))
            sid = sb.sandbox_id
        except Exception as exc:
            definitely_rejected = isinstance(exc, CloudApiError) and isinstance(exc.status_code, int) and 400 <= exc.status_code < 500
            candidate = getattr(exc, "sandbox_id", None)
            if isinstance(candidate, str) and re.fullmatch(r"[A-Za-z0-9-]+", candidate):
                sid = candidate
            steps.record("create", "FAIL", **safe_error(exc))
            return
        steps.record("create", "SUBMITTED")
        require(isinstance(sid, str) and re.fullmatch(r"[A-Za-z0-9-]+", sid), "current bound handle")
        remote = raw_detail()
        owned = True
        require(isinstance(sb, cls) and sb.team_id == team and sb.sandbox_domain == raw.base_url.host[4:]
                and sb.result.sandbox.access_token and sb.result.sandbox.sandbox_id == remote.get("sandboxID"),
                "current bound handle")
        steps.record("create", "PASS", independently_confirmed=200, envd_version=remote.get("envdVersion"))
        await steps.run("get_info", sb.get_info, lambda obj: detail(obj, "running"))
        await steps.run("list_running", lambda: list_state("running"), lambda facts: facts)
        await steps.run("envd_health", readiness, lambda facts: facts)

        def output_ok(result):
            require(result.exit_code == 0 and result.stdout == "preview-sdk-ok", "command output")

        await steps.run("commands_run", lambda: sb.commands.run("printf preview-sdk-ok", timeout=12), output_ok)
        if ingress_vpc:
            await verify_l4(sb, steps)
        else:
            steps.record("allocate_l4_endpoint", "NOT_RUN", reason="no ingress VPC supplied")
        timeout_result = await steps.run("update_timeout", lambda: sb.update(timeout=600), updated)
        if timeout_result is not None:
            def check_timeout():
                from datetime import datetime, timezone
                info = raw_detail()
                expiry = datetime.fromisoformat(info["endAt"].replace("Z", "+00:00"))
                remaining = (expiry - datetime.now(timezone.utc)).total_seconds()
                require(550 <= remaining <= 615, "timeout reflected")
            await steps.run("update_timeout_readback", check_timeout)
        written = await steps.run("file_inputs_before_pause", write_files, lambda facts: facts)
        paused = await steps.run("pause", lambda: sb.pause(request_timeout=70), accepted)
        if paused is not None:
            await steps.run("get_after_pause", lambda: await_detail("paused", 45), lambda facts: facts)
            await steps.run("list_paused", lambda: list_state("paused"), lambda facts: facts)
        def connected(value):
            require(value is sb and value.sandbox_id == sid and value.team_id == team, "reconnected handle")
            return {"after_pause_accepted": paused is not None}
        connected_sb = await steps.run("connect", lambda: sb.connect(timeout=180, request_timeout=100), connected)
        if connected_sb is not None:
            await steps.run("get_after_connect", lambda: await_detail("running", 45), lambda facts: facts)
            await steps.run("envd_health_after_connect", readiness, lambda facts: facts)
            await steps.run("commands_after_connect", lambda: sb.commands.run("printf preview-sdk-ok", timeout=12), output_ok)
            if written is not None:
                await steps.run("file_inputs_after_connect", lambda: read_files(connected_sb), lambda facts: facts)
        # Check what the service acknowledges and which state it reports. The
        # pause response alone cannot identify what was preserved in memory.
        if connected_sb is not None:
            try:
                alternate = await resolve(sb.pause(memory=False, request_timeout=40))
                facts = accepted(alternate)
            except CloudApiError as exc:
                verdict = "SERVICE_REJECTED" if exc.status_code in (400, 409, 422) else "FAIL"
                steps.record("pause_memory_false", verdict, **safe_error(exc))
            else:
                steps.record("pause_memory_false", "PASS", requested_memory=False, **facts)
                await steps.run("get_after_pause_memory_false", lambda: await_detail("paused", 45), lambda facts: facts)
                await asyncio.sleep(5)
                connected_sb = await steps.run("connect_after_pause_memory_false", lambda: sb.connect(timeout=180), connected)
        if connected_sb is not None:
            # The regional control plane can still reject a mutation just after
            # envd becomes reachable. Exercise one write on a settled instance.
            await asyncio.sleep(20)
            await steps.run("running_before_mutations", lambda: await_detail("running", 30), lambda facts: facts)
            await steps.run("health_before_mutations", readiness, lambda facts: facts)
        if volume and connected_sb is not None:
            await steps.run("append_mounts", lambda: check_named_volume(
                connected_sb, volume, os.environ["SDK_ACCEPTANCE_MOUNT_FILE"], os.environ["SDK_ACCEPTANCE_MOUNT_SHA256"]),
                lambda facts: facts)
        elif volume:
            steps.record("append_mounts", "NOT_RUN", reason="no reconnected mount source")
        else:
            steps.record("append_mounts", "NOT_RUN", reason="no named read-only fixture volume supplied")
        if connected_sb is not None:
            await steps.run("network_effect", lambda: verify_egress(connected_sb, steps))
        else:
            steps.record("network_effect", "NOT_RUN", reason="reconnect failed")
        await steps.run("kill", sb.kill, accepted)
        await steps.run("get_after_kill", ended, lambda facts: facts)
        observation = await list_state("terminated")
        steps.record("list_terminated", "PASS" if observation["found"] else "NOT_OBSERVED", **observation)
    except Exception as exc:
        if steps.results.get("create", {}).get("status") == "SUBMITTED":
            steps.record("create", "FAIL", **safe_error(exc))
        else:
            steps.record("scenario", "FAIL", **safe_error(exc))
    finally:
        try:
            if not owned and sid is None and not definitely_rejected:
                deadline = time.monotonic() + 24
                candidates = find_marker(raw, marker)
                while not candidates and time.monotonic() < deadline:
                    await asyncio.sleep(2)
                    candidates = find_marker(raw, marker)
                steps.record("uncertain_create_lookup", "OBSERVED", matching_ids=len(candidates))
                require(len(candidates) == 1, "own resource cleanup")
                sid = candidates.pop()
            if sid:
                path = "/sandboxes/" + quote(sid, safe="")
                before = raw.get(path)
                if before.status_code != 404:
                    require(before.status_code == 200 and matches(before.json().get("metadata")),
                            "own resource cleanup")
                    deleted = raw.delete(path)
                    steps.record("independent_cleanup_delete", "OBSERVED", http=deleted.status_code)
                final = raw.get(path)
                require(final.status_code == 404, "own resource cleanup")
                body = final.json() if final.content else {}
                require(body.get("code", body.get("Code")) in (None, "", 404, "404", "SandboxNotFound"),
                        "own resource cleanup")
                steps.record("independent_final_get", "PASS", http=404)
        except Exception as exc:
            steps.record("independent_cleanup", "FAIL", **safe_error(exc))
            raise RuntimeError("owned Sandbox cleanup unconfirmed") from None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--mode", choices=("both", "explicit-sync", "auto-async"), default="both")
    parser.add_argument("--region", default="cn-hangzhou")
    args = parser.parse_args()
    if Version(__version__) != Version("0.0.1-preview.1") or not re.fullmatch(r"[a-z0-9-]+", args.region):
        parser.error("this test requires the preview wheel and an official region")
    report = {"version": __version__, "region": args.region, "modes": {}}
    args.output.touch(exist_ok=False)
    def persist():
        args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    ref_key = os.environ.get("E2B_API_KEY")
    team = os.environ.get("SDK_ACCEPTANCE_READ_TEAM_ID")
    template = os.environ.get("SDK_ACCEPTANCE_READ_TEMPLATE_ID")
    if not team or not template or not ref_key:
        report["preflight"] = {"status": "NOT_RUN", "reason": "missing authorized Team, second-generation template or reference key"}
        persist()
        return 2
    pop = f"sandbox.{args.region}.aliyuncs.com"
    from agent_sandbox_sdk.models import SandboxInfo
    try:
        cloud = AgentSandbox(endpoint=pop, request_timeout=15)
        validate_team(cloud, team, ref_key)
        record = cloud.Template.get_info(template, team_id=team).template
        require(record.team_id == team and record.template_id == template and
                record.template_type in (UNSET, "default") and getattr(record.status, "state", None) == "ready", "owned ready template")
        ingress = os.environ.get("SDK_ACCEPTANCE_L4_INGRESS_VPC")
        ingress_vpc = json.loads(ingress) if ingress else None
        report["preflight"] = {"status": "PASS", "configured_team_and_key_matched_via_pop": True}
        persist()
        with httpx.Client(base_url=f"https://api.{args.region}.e2b.fc.aliyuncs.com",
                          headers={"X-API-Key": ref_key}, verify=ssl.create_default_context(),
                          trust_env=False, timeout=20, follow_redirects=False) as raw:
            for mode in (("explicit-sync", "auto-async") if args.mode == "both" else (args.mode,)):
                steps = Checks(report["modes"].setdefault(mode, {}), persist)
                asyncio.run(scenario(mode, pop, team, template, ingress_vpc, ref_key, raw, steps, SandboxInfo))
    except Exception as exc:
        report["error"] = safe_error(exc)
        persist()
        return 1
    statuses = {step["status"] for mode in report["modes"].values() for step in mode.values()}
    if "FAIL" in statuses or "ERROR" in statuses:
        return 1
    return 2 if statuses & {"NOT_RUN", "NOT_OBSERVED", "SERVICE_REJECTED"} else 0


if __name__ == "__main__":
    sys.exit(main())
