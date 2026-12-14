"""Run the preview extension suites against live resources. See tests/README.md."""

import argparse
import asyncio
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import inspect
import json
import os
from pathlib import Path
import secrets
import shlex
import signal
import sys
import time
import traceback

import httpx

from agent_sandbox_sdk import AgentSandbox, CloudApiError, UNSET


async def resolve(value):
    return await value if inspect.isawaitable(value) else value


class MissingConfiguration(Exception):
    pass


def required(name):
    if not os.environ.get(name):
        raise MissingConfiguration(name)
    return os.environ[name]


def has_request_id(meta):
    value = getattr(meta, "request_id", None)
    return isinstance(value, str) and bool(value.strip())


def receipt(result, status=200):
    meta = result.api_metadata
    assert meta.status_code == status and has_request_id(meta)
    return result


async def absent(request, code=None):
    """Match the expected POP resource code, or a sandbox gateway 404."""
    try:
        await resolve(request())
    except CloudApiError as exc:
        expected = (code,) if code is not None else (UNSET, None, "", 404, "404", "SandboxNotFound")
        if exc.status_code != 404 or exc.code not in expected:
            raise
        return True
    return False


async def eventually(condition, *, timeout=45, delay=2):
    deadline = time.monotonic() + timeout
    while not await condition():
        if time.monotonic() >= deadline:
            raise AssertionError(condition.__name__)
        await asyncio.sleep(delay)


async def reads(resource, team, result):
    metrics = receipt(await resolve(resource("Metrics").get_info(
        team_id=team, metric_names=["cpuUsedCores"], period=60))).metric_data
    assert metrics.period == 60 and [m.metric_name for m in metrics.results] == ["cpuUsedCores"]
    end = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    start_time, end_time = (t.strftime("%Y-%m-%dT%H:%M:%SZ") for t in (end - timedelta(hours=24), end))
    usage = receipt(await resolve(resource("ResourceUsage").get_info(
        team_id=team, usage_names=["activeVCPU"], start_time=start_time, end_time=end_time,
        granularity="Hour"))).resource_usage
    assert usage.granularity == "Hour" and usage.groups
    assert (usage.start_time, usage.end_time) == (start_time, end_time)
    assert all([item.usage_name for item in group.items] == ["activeVCPU"] for group in usage.groups)
    template = resource("Template")
    page = receipt(await resolve(template.list_available(team_id=team, limit=1)))
    assert len(page.items) == 1
    for alias, expected in (("base", True), ("sdk-" + secrets.token_hex(10), False)):
        assert await resolve(template.alias_exists(alias, team_id=team)) is expected
        assert await resolve(template.exists(alias, team_id=team)) is expected
    result.update(metric_results=len(metrics.results), usage_groups=len(usage.groups),
                  available=len(page.items), alias_controls=True)


async def group(resource, team, result):
    target = required("SDK_TEST_RESOURCE_GROUP_ID")
    teams = resource("Team")
    name = "sdkrg" + secrets.token_hex(8)
    assert not await resolve(teams.list(name=name).next_items())
    created = await resolve(teams.create(name=name, description=name))
    tid = created.team.team_id
    assert isinstance(tid, str) and tid and tid != team

    async def detail(*, cleanup=False):
        response = await resolve(teams.get_info(tid))
        if not cleanup:
            receipt(response)
        assert response.api_metadata.status_code == 200
        current = response.team
        assert current.team_id == tid and current.name == current.description == name
        return current.resource_group_id

    async def moved():
        return await detail() == target

    async def deleted():
        return await absent(lambda: teams.get_info(tid), "TeamNotFound") and not await resolve(
            teams.list(name=name).next_items())

    try:
        receipt(created)
        assert await detail() != target
        receipt(await resolve(resource("ResourceGroup").change(
            resource_id=tid, resource_type="Team", new_resource_group_id=target)))
        await eventually(moved)
        result["moved"] = True
    finally:
        await detail(cleanup=True)
        receipt(await resolve(teams.delete(tid)))
        await eventually(deleted, timeout=130)
        result["team_deleted"] = True


async def volume(resource, team, result):
    volumes = resource("Volume")
    name = "sdkvol-" + secrets.token_hex(8)
    config = dict(bucket_name=required("SDK_ACCEPTANCE_OSS_BUCKET"), bucket_path="/input/",
                  read_only=True, endpoint=required("SDK_ACCEPTANCE_OSS_ENDPOINT"))

    async def available():
        page = receipt(await resolve(volumes.list_available(team_id=team)))
        return [item["volumeID"] for item in page.items if item.get("name") == name]

    assert not await available()
    created = await resolve(volumes.create(name, team_id=team, oss_volume_config=config))
    vid = created.volume.volume_id
    assert isinstance(vid, str) and vid

    async def listed():
        return await available() == [vid]

    async def deleted():
        return await absent(lambda: volumes.get_info(vid, team_id=team), "VolumeNotFound") and not await available()

    try:
        receipt(created, 201)
        await eventually(listed)
        result["listed_by_name_and_id"] = True
    finally:
        response = await resolve(volumes.get_info(vid, team_id=team))
        assert response.api_metadata.status_code == 200
        detail = response.volume
        assert (detail.volume_id, detail.team_id, detail.name) == (vid, team, name)
        assert detail.oss_volume_config.bucket_name == config["bucket_name"]
        receipt(await resolve(volumes.delete(vid, team_id=team)))
        await eventually(deleted)
        result["volume_deleted"] = True


async def domain(resource, team, result):
    domains = resource("CustomDomain")
    wildcard = required("SDK_TEST_DOMAIN")
    assert wildcard.startswith("*.")
    host = "api." + wildcard[2:]
    name = "sdk-" + secrets.token_hex(8)
    updated = name + "-updated"
    cert = dict(cert_name=name, certificate=Path(required("SDK_TEST_CERT_FILE")).read_text(),
                private_key=Path(required("SDK_TEST_KEY_FILE")).read_text())

    async def listed():
        page = domains.list(page_number=1, page_size=50)
        while page.has_next:
            items = await resolve(page.next_items())
            assert page.last_metadata.status_code == 200 and has_request_id(page.last_metadata)
            for item in items:
                if item.domain_name == host:
                    return item.description
        return None

    async def visible():
        return await listed() == name

    async def deleted():
        return await absent(lambda: domains.get_info(domain_name=wildcard), "NotFound") and await listed() is None

    assert await deleted()
    try:
        created = receipt(await resolve(domains.create(domain_name=wildcard, description=name, cert_config=cert)))
        assert (created.domain_name, created.description) == (host, name)
        before = receipt(await resolve(domains.get_info(domain_name=wildcard)))
        assert (before.domain_name, before.description) == (host, name)
        await eventually(visible)
        result["listed"] = True
        changed = receipt(await resolve(domains.update(domain_name=wildcard, description=updated)))
        assert (changed.domain_name, changed.description) == (host, updated)
        detail = receipt(await resolve(domains.get_info(domain_name=wildcard)))
        assert (detail.domain_name, detail.description) == (host, updated)
        result["updated"] = True
    finally:
        try:
            current = await resolve(domains.get_info(domain_name=wildcard))
            assert current.api_metadata.status_code == 200
        except CloudApiError as exc:
            if exc.status_code != 404 or exc.code != "NotFound" or result.get("listed"):
                raise
        else:
            assert current.domain_name == host and current.description in (name, updated)
            receipt(await resolve(domains.delete(domain_name=wildcard)))
            await eventually(deleted)
            result["domain_deleted"] = True


async def tags(template, team, name, tid, build_id, result):
    async def discoverable():
        token = None
        seen = set()
        while True:
            page = receipt(await resolve(template.list_available(team_id=team, limit=100, next_token=token)))
            if any(row.get("templateID") == tid for row in page.items):
                return True
            token = page.next_token
            if not token:
                return False
            assert token not in seen
            seen.add(token)

    await eventually(discoverable)
    assert await resolve(template.exists(name, team_id=team))
    assert await resolve(template.alias_exists(name, team_id=team))
    result["discovered"] = True

    async def read(target):
        return receipt(await resolve(template.get_tags(target, team_id=team))).items

    mark = "check-" + secrets.token_hex(6)
    initial = await read(tid)
    source = next(row["tag"] for row in initial if row.get("buildID") == build_id and row.get("tag"))
    assert all(row["tag"] != mark for row in initial)

    async def visible():
        return any(row["tag"] == mark and row["buildID"] == build_id for row in await read(name))

    async def removed():
        return all(row["tag"] != mark for row in await read(name))

    assigned = await resolve(template.assign_tags(name + ":" + source, [mark], team_id=team))
    try:
        receipt(assigned, 201)
        assert mark in assigned.tags and assigned.build_id == build_id
        await eventually(visible)
        result["tag_visible"] = True
    finally:
        receipt(await resolve(template.remove_tags(name, [mark], team_id=team)), 204)
        await eventually(removed)
        assert any(row["tag"] == source and row["buildID"] == build_id for row in await read(tid))
        result["tag_removed"] = True


def build_ready(status, *, background):
    assert status != "error", "template build failed"
    assert background or status == "ready", "foreground build returned before ready"
    return status == "ready"


@contextmanager
def build_deadline(seconds):
    """Interrupt a blocking build in the POSIX live runner."""
    if not hasattr(signal, "setitimer"):
        yield
        return

    def expired(*_):
        raise TimeoutError("live template build timed out")

    before = signal.signal(signal.SIGALRM, expired)
    try:
        signal.setitimer(signal.ITIMER_REAL, seconds)
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, before)


async def build(resource, team, result, *, timeout=240):
    template = resource("Template")
    image = os.environ.get("SDK_ACCEPTANCE_TEMPLATE_IMAGE")
    if not image:
        existing = await resolve(template.get_info(required("SANDBOX_TEMPLATE_ID"), team_id=team))
        image = existing.template.build_config.image
    assert isinstance(image, str) and image

    for method in ("build_in_background", "build"):
        name = "sdk-" + secrets.token_hex(10)
        assert not await resolve(template.exists(name, team_id=team))
        row = result[method] = {}
        tid = None

        async def create():
            nonlocal tid
            try:
                with build_deadline(timeout):
                    pending = getattr(template, method)(template().from_image(image), name, team_id=team)
                created = await resolve(pending)
            except (Exception, asyncio.CancelledError) as exc:
                # Capture the reservation before wait_for converts cancellation to TimeoutError.
                tid = getattr(exc, "template_id", None)
                raise
            tid = created.template_id
            return created

        try:
            created = await asyncio.wait_for(create(), timeout)
            receipt(created, 202)
            assert created.request_metadata.status_code == 202 and has_request_id(created.request_metadata)
            assert tid and created.build_id and created.name == name
            row["statuses"] = []

            async def ready():
                status = receipt(await resolve(template.get_build_status(
                    tid, created.build_id, team_id=team, logs_offset=0)))
                assert (status.template_id, status.build_id) == (tid, created.build_id)
                row["statuses"].append(status.status)
                if build_ready(status.status, background=method == "build_in_background"):
                    row["logs"] = len(status.log_entries)
                    return True
                return False

            await eventually(ready, timeout=120)
            assert row["logs"] > 0
            if method == "build":
                await tags(template, team, name, tid, created.build_id, row)
        finally:
            if tid:
                receipt(await resolve(template.delete(tid, team_id=team, physical_only=True)))

                async def deleted():
                    return await absent(lambda: template.get_info(tid, team_id=team), "TemplateNotFound")

                await eventually(deleted)
                row["deleted"] = True


async def exercise_git(sb, result):
    base = "/tmp/sdk-test-" + secrets.token_hex(8)
    repo, dest, remote = base + "/work", base + "/copy", "file://" + base + "/bare"
    local = dict(scope="local", path=repo)
    methods = result["git"] = []

    async def call(method, *args, **kwargs):
        value = await resolve(method(*args, **kwargs))
        if hasattr(value, "exit_code"):
            assert value.exit_code == 0
        if method.__name__ not in methods:
            methods.append(method.__name__)
        return value

    async def cmd(command):
        reply = await resolve(sb.commands.run(command))
        assert reply.exit_code == 0
        return reply.stdout.strip()

    git = sb.git

    async def commit(value):
        await cmd(f"printf {value} > {repo}/f")
        await call(git.add, repo, files=["f"])
        await call(git.commit, repo, value)

    await cmd(f"mkdir {base} && git init -q --bare --initial-branch=main {base}/bare")
    await call(git.init, repo, initial_branch="main")
    await call(git.configure_user, "SDK test", "git@example.invalid", **local)
    await call(git.set_config, "sdk.label", "ok", **local)
    assert await call(git.get_config, "sdk.label", **local) == "ok"
    await cmd(f"touch {repo}/f")
    assert (await call(git.status, repo)).has_untracked
    await commit("one")
    await call(git.remote_add, repo, "origin", remote)
    assert await call(git.remote_get, repo, "origin") == remote
    await call(git.push, repo, "origin", "main", set_upstream=True)
    await call(git.create_branch, repo, "topic")
    assert (await call(git.branches, repo)).current_branch == "topic"
    await cmd(f"printf changed > {repo}/f")
    await call(git.add, repo, files=["f"])
    assert (await call(git.status, repo)).has_staged
    await call(git.reset, repo, mode="mixed", target="HEAD", paths=["f"])
    assert not (await call(git.status, repo)).has_staged
    await call(git.restore, repo, ["f"], staged=False, worktree=True, source="HEAD")
    assert await cmd(f"cat {repo}/f") == "one"
    await commit("two")
    await call(git.push, repo, "origin", "topic", set_upstream=True)
    await call(git.clone, remote, dest, branch="topic", depth=1)
    assert await cmd(f"git -C {repo} rev-list --count HEAD") == "2"
    assert await cmd(f"git -C {dest} rev-list --count HEAD") == "1"
    assert await cmd(f"git -C {dest} branch --show-current") == "topic"
    assert await cmd(f"cat {dest}/f") == "two"
    await commit("three")
    await call(git.push, repo, "origin", "topic", set_upstream=True)
    await call(git.pull, dest)
    assert await cmd(f"cat {dest}/f") == "three"
    await call(git.checkout_branch, repo, "main")
    assert await cmd(f"cat {repo}/f") == "one"
    await call(git.delete_branch, repo, "topic", force=True)
    assert "topic" not in (await call(git.branches, repo)).branches
    await call(git.dangerously_authenticate, "test", "fake", host="fixture.invalid", protocol="https")
    assert await cmd("printf 'protocol=https\\nhost=fixture.invalid\\n\\n' | "
                     "GIT_TERMINAL_PROMPT=0 git credential fill | grep -c '^password=fake$'") == "1"
    assert len(methods) == 19


# A private HTTP test listener validates the two SDK helpers independently
# of any hosted MCP implementation. It reads the current fixture on every POST.
LISTENER = """
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/mcp":
            self.send_error(404)
            return
        token = Path("/etc/mcp-gateway/.token").read_text()
        if self.headers.get("Authorization") != "Bearer " + token:
            self.send_error(401)
            return
        self.send_response(200)
        self.end_headers()
        self.wfile.write(self.rfile.read(int(self.headers["Content-Length"])))
HTTPServer(("0.0.0.0", 50005), Handler).serve_forever()
"""


async def mcp_helpers(sb, result):
    url = sb.get_mcp_url()
    assert url == f"https://{sb.get_host(50005)}/mcp" and sb.traffic_access_token
    path = "/etc/mcp-gateway/.token"
    launch = shlex.join(["python3", "-c", LISTENER])
    token = secrets.token_hex(16)
    command = (f"umask 077; mkdir -p /etc/mcp-gateway && (set -C; printf {token} > {path}) || exit 1\n"
               f"nohup {launch} </dev/null >/dev/null 2>&1 &")
    assert (await resolve(sb.commands.run(command, user="root"))).exit_code == 0
    first = await resolve(sb.get_mcp_token())
    assert first == token
    second = secrets.token_hex(16)
    assert (await resolve(sb.commands.run(f"printf {second} > {path}", user="root"))).exit_code == 0
    current = await resolve(sb.get_mcp_token())
    assert current == second

    marker = secrets.token_bytes(16)
    async with httpx.AsyncClient(timeout=10, headers={"e2b-traffic-access-token": sb.traffic_access_token}) as http:
        async def post(bearer):
            return await http.post(url, content=marker, headers={"Authorization": "Bearer " + bearer})

        async def listening():
            reply = await post(first)
            if reply.status_code in (502, 503):
                return False
            assert reply.status_code == 401
            return True

        await eventually(listening, timeout=20)
        reply = await post(current)
        assert reply.status_code == 200 and reply.content == marker
        result["mcp_http_fixture"] = {"old_token": 401, "current_token": 200, "bytes": len(marker)}


async def git(resource, team, result):
    sandbox = resource("Sandbox")
    template = required("SANDBOX_TEMPLATE_ID")
    params = {}
    if os.environ.get("SANDBOX_METRICS_ID"):
        params["sandbox_id"] = required("SANDBOX_METRICS_ID")
        for field, variable in (("start", "SANDBOX_METRICS_FROM"), ("end", "SANDBOX_METRICS_TO")):
            params[field] = datetime.fromisoformat(required(variable).replace("Z", "+00:00"))
    started = datetime.now(timezone.utc) - timedelta(minutes=1)
    sb = await resolve(sandbox.create(template_id=template, team_id=team, timeout=540,
                                      network={"allow_public_traffic": False}))

    async def sampled():
        start = params.get("start", started)
        end = params.get("end", datetime.now(timezone.utc))
        if params:
            samples = await resolve(sandbox.get_metrics(**params))
        else:
            samples = await resolve(sb.get_metrics(start=start, end=end))
        result["metric_samples"] = len(samples)
        assert all(sample.cpu_count > 0 and sample.mem_total > 0
                   and int(start.timestamp()) <= sample.timestamp.timestamp() <= end.timestamp()
                   for sample in samples)
        return bool(samples)

    async def ready():
        return await resolve(sb.is_running())

    async def deleted():
        return await absent(lambda: sandbox.get_info(sb.sandbox_id, team_id=team))

    try:
        await eventually(ready)
        await exercise_git(sb, result)
        await mcp_helpers(sb, result)
        await eventually(sampled, timeout=0 if params else 180, delay=10)
    finally:
        receipt(await resolve(sb.kill()), 204)
        await eventually(deleted)
        result["sandbox_deleted"] = True


SUITES = {"reads": reads, "git": git, "build": build, "volume": volume, "group": group, "domain": domain}


async def run(mode, suite):
    result = {"mode": mode, "suite": suite}
    try:
        is_domain = suite == "domain"
        endpoint = required("SDK_TEST_DOMAIN_ENDPOINT" if is_domain else "SANDBOX_ENDPOINT")
        team = None if is_domain or suite == "group" else required("SANDBOX_TEAM_ID")
        client = AgentSandbox(endpoint=endpoint, request_timeout=30, retries=0,
                              api_key=required("E2B_API_KEY") if team else None, api_key_team_id=team)

        def resource(name):
            return getattr(client, ("Async" if mode == "async" else "") + name)

        await SUITES[suite](resource, team, result)
        result["status"] = "PASS"
    except MissingConfiguration as exc:
        result.update(status="NOT_RUN", missing=exc.args[0])
    except Exception as exc:
        status = getattr(exc, "status_code", None)
        result.update(status="FAIL", error=type(exc).__name__, http=status if type(status) is int else None,
                      request_id=has_request_id(exc),
                      lines=[f.lineno for f in traceback.extract_tb(exc.__traceback__) if f.filename == __file__])
        if isinstance(exc, CloudApiError):
            if exc.code in ("NotFound", "InvalidParameter", "InvalidAction", "Forbidden",
                            "VolumeNotFound", "TeamNotFound", "TemplateNotFound", "AccessDenied"):
                result["code"] = exc.code
            if is_domain and exc.status_code == 400:
                result["cname_rejected"] = isinstance(exc.message, str) and "cname" in exc.message.lower()
    print(json.dumps(result), flush=True)
    return {"PASS": 0, "NOT_RUN": 2, "FAIL": 1}[result["status"]]


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Python assertions must be enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["sync", "async"], required=True)
    parser.add_argument("--suite", choices=["all", *SUITES], required=True)
    args = parser.parse_args()
    selected = SUITES if args.suite == "all" else [args.suite]
    codes = [asyncio.run(run(args.mode, suite)) for suite in selected]
    sys.exit(1 if 1 in codes else max(codes))
