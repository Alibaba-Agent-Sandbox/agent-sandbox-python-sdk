"""Exercise installed SDK methods on an explicitly selected real POP endpoint.

Run with the official Alibaba Cloud credential chain already configured. With
--owned-team, the script also creates a uniquely named Team, tests only that
Team and its quota, and independently verifies deletion. JSON lines contain
operation names and outcomes, never credentials, IDs, headers or raw payloads.
For --owned-snapshot, set SDK_ACCEPTANCE_OWNED_TEAM_ID, SDK_ACCEPTANCE_OWNED_SANDBOX_ID
and SDK_ACCEPTANCE_SNAPSHOT_NAME to a disposable running MicroVM sandbox under a
named Team and a new snapshot name. Keep the sandbox running until the test exits.
"""

import argparse
import asyncio
import csv
import inspect
import json
import os
import re
import uuid
from pathlib import Path

from agent_sandbox_sdk import (
    AgentSandbox, CloudApiError, CloudResponseContractError,
    UNSET, __version__,
)


ROUTES = Path(__file__).resolve().parents[1] / "fixtures" / "control_routes.tsv"


def require(condition):
    if not condition:
        raise AssertionError("response did not satisfy the business assertion")


def present(value):
    return isinstance(value, str) and bool(value.strip())


async def resolve(value):
    return await value if inspect.isawaitable(value) else value


class Calls:
    def __init__(self, client, direction, report):
        self.client = client
        self.direction = direction
        self.report = report
        self.failed = False
        with ROUTES.open(encoding="utf-8") as source:
            self.actions = {
                row["resource_method"]: row["action"] for row in csv.DictReader(source, delimiter="\t")
            }

    def record(self, method, verdict, stage, **fields):
        if verdict in {"CLOUD_ERROR", "RESPONSE_CONTRACT_ERROR", "ASSERTION_OR_CLIENT_ERROR"}:
            self.failed = True
        print(json.dumps({"version": __version__, "direction": self.direction,
                          "action": self.actions[method], "method": method, "stage": stage,
                          "verdict": verdict, **fields}, sort_keys=True), file=self.report, flush=True)

    async def call(self, method, *, check=None, stage="read", want_missing=False, **params):
        self.absent = False
        group, name = method.split(".")
        if self.direction == "async":
            group = "Async" + group
        metadata = None
        try:
            result = await resolve(getattr(getattr(self.client, group), name)(**params))
            if name == "list":
                page = result
                result = await resolve(page.next_items())
                metadata = page.last_metadata
                require(isinstance(result, list))
                if getattr(page.last_result, "next_token", UNSET) is None:
                    require(page.next_token is None and page.has_next is False)
            else:
                metadata = result.api_metadata
            require(200 <= metadata.status_code < 300)
            if check is not None:
                check(result)
            verdict = "EMPTY_PAGE" if name == "list" and not result else "PASS"
            if want_missing:
                verdict = "STILL_PRESENT"
            extra = {}
            if name == "get_info" and want_missing and method == "Team.get_info":
                state = result.team.status
                if state in {"active", "deleting", "delete_failed"}:
                    extra["state"] = state
            self.record(method, verdict, stage, http=metadata.status_code, **extra)
            return result
        except CloudResponseContractError as exc:
            field = exc.field_path if re.fullmatch(r"[\w.$\[\]]{1,100}", exc.field_path) else "<field>"
            self.record(method, "RESPONSE_CONTRACT_ERROR", stage, http=exc.status_code, field=field)
        except CloudApiError as exc:
            code = exc.code if isinstance(exc.code, str) and re.fullmatch(r"[A-Za-z.0-9_-]{1,70}", exc.code) else None
            status = exc.status_code if isinstance(exc.status_code, int) else None
            # An unknown action, permission error or failed request does not prove deletion.
            not_found = {
                "Team.get_info": {"TeamNotFound", "ResourceNotFound.Team"},
                "Quota.get_info": {"ResourceQuotaNotFound", "QuotaNotFound"},
                "Snapshot.get_info": {"SnapshotNotFound"},
                "Volume.get_info": {"VolumeNotFound"},
                "WarmPool.get_info": {"WarmPoolNotFound"},
                "TemplateCache.get_info": {"TemplateCacheNotFound"},
                "CustomDomain.get_info": {"CustomDomainNotFound", "NotFound"},
            }
            missing = code in not_found.get(method, set())
            self.absent = missing and status == 404
            verdict = "CLOUD_ERROR"
            if want_missing and self.absent:
                verdict = "NEGATIVE_NOT_FOUND" if stage == "absent-fixture" else "CONFIRMED_ABSENT"
            if stage == "absent-fixture" and method == "TemplateCache.get_info" and code == "TemplateNotFound" and status == 404:
                verdict = "NEGATIVE_MISSING_TEMPLATE"
            self.record(method, verdict, stage, http=status, code=code)
        except Exception as exc:
            self.record(method, "ASSERTION_OR_CLIENT_ERROR", stage, error=type(exc).__name__,
                        http=getattr(metadata, "status_code", None))
        return None


# A successful list can be empty. Nonempty pages must carry usable identities.
def valid_items(key):
    return lambda rows: require(all(present(getattr(item, key)) for item in rows))


async def reads(calls):
    team_id = os.environ.get("SDK_ACCEPTANCE_READ_TEAM_ID")
    teams = await calls.call("Team.list", max_results=1, check=valid_items("team_id"))
    team_id = team_id or (teams[0].team_id if teams else None)
    if team_id:
        await calls.call("Team.get_info", team_id=team_id,
                         check=lambda result: require(result.team.team_id == team_id))
    for group, field, key, scoped in (
        ("CustomDomain", "custom_domain", "domain", False),
        ("Quota", "quota", "tag_value", False),
        ("ApiKey", "api_key", "api_key_id", True),
        ("Volume", "volume", "volume_id", True),
        ("Snapshot", "snapshot", "snapshot_id", True),
        ("TemplateCache", "template_cache", "template_id", True),
        ("WarmPool", "warm_pool", "template_id", True),
        ("Template", "template", "template_id", True),
        ("Sandbox", None, "sandbox_id", True),
    ):
        if scoped and not team_id:
            continue
        scope = {"team_id": team_id} if scoped else {}
        items = await calls.call(group + ".list", **scope, max_results=1, check=valid_items(key))
        if group == "Quota":
            owner = team_id or (items[0].tag_value if items else None)
            if owner:
                await calls.call("Quota.get_info", team_id=owner,
                                 check=lambda obj: require(obj.quota.tag_value == owner))
        elif items:
            identity = getattr(items[0], key)

            def same_identity(response):
                obj = getattr(response, field) if field else response
                require(getattr(obj, key) == identity)
                owner = getattr(obj, "team_id", UNSET)
                if scoped and owner is not UNSET:
                    require(owner == team_id)

            await calls.call(group + ".get_info", check=same_identity, **scope, **{key: identity})


async def verify_absent(calls, method, **arguments):
    for delay in (0, 1, 2, 4, 8, 12, 16, 20, 24):
        if delay:
            await asyncio.sleep(delay)
        result = await calls.call(method, stage="confirm-delete", want_missing=True, **arguments)
        if calls.absent:
            return True
        if result is None:
            return False
    return False


async def owned_team(calls):
    marker = "sdktest-" + uuid.uuid4().hex[:14]
    before = await calls.call("Team.list", name=marker, max_results=10, stage="before-create",
                              check=lambda rows: require(all(item.name == marker for item in rows)))
    if before != []:
        raise RuntimeError("could not confirm the new Team name was unused")
    team_id = None
    quota_written = False
    try:
        created = await calls.call("Team.create", name=marker, description=marker, stage="create-owned",
                                   check=lambda r: require(r.team.name == marker and present(r.team.team_id)))
        if created is not None:
            team_id = created.team.team_id
        else:
            # An uncertain transport or malformed response may follow a successful create.
            matches = await calls.call("Team.list", name=marker, max_results=10, stage="reconcile-create")
            owned = [item for item in matches or [] if item.name == marker and item.description == marker]
            if len(owned) != 1 or not present(owned[0].team_id):
                raise RuntimeError("could not confirm creation of the named test Team")
            team_id = owned[0].team_id
        await calls.call("Team.get_info", team_id=team_id, stage="read-created",
                         check=lambda r: require(r.team.team_id == team_id and r.team.name == marker))
        changed = marker + "-updated"
        await calls.call("Team.update", team_id=team_id, description=changed, stage="update-owned",
                         check=lambda r: require(r.team.team_id == team_id and r.team.description == changed))
        await calls.call("Team.get_info", team_id=team_id, stage="read-updated",
                         check=lambda r: require(r.team.team_id == team_id and r.team.description == changed))
        await calls.call("Quota.get_info", team_id=team_id, stage="preflight-owned-quota", want_missing=True)
        if calls.absent:
            # Zero reserves no instance capacity from the other teams of the account.
            quota_written = True
            await calls.call("Quota.update", team_id=team_id, cpu=0, memory_size=0, instance_count=0,
                             stage="update-owned", check=lambda r: require(
                                 r.quota.tag_value == team_id and r.quota.instance_count == 0))
            await calls.call("Quota.get_info", team_id=team_id, stage="read-updated", check=lambda r: require(
                r.quota.tag_value == team_id and r.quota.instance_count == 0))
    finally:
        if team_id is not None:
            try:
                if quota_written:
                    await calls.call("Quota.delete", team_id=team_id, stage="delete-owned")
                    if not await verify_absent(calls, "Quota.get_info", team_id=team_id):
                        raise RuntimeError("independent test quota deletion check failed")
            finally:
                await calls.call("Team.delete", team_id=team_id, stage="delete-owned")
                if not await verify_absent(calls, "Team.get_info", team_id=team_id):
                    remaining = await calls.call("Team.list", name=marker, max_results=10,
                                                 stage="confirm-delete-list", check=lambda rows: require(rows == []))
                    if remaining != []:
                        raise RuntimeError("independent test Team deletion check failed")


async def owned_snapshot(calls):
    team = os.environ.get("SDK_ACCEPTANCE_OWNED_TEAM_ID")
    sandbox = os.environ.get("SDK_ACCEPTANCE_OWNED_SANDBOX_ID")
    name = os.environ.get("SDK_ACCEPTANCE_SNAPSHOT_NAME")
    if not all(present(field) for field in (team, sandbox, name)):
        raise ValueError("The owned Team, sandbox and new snapshot name must be configured")
    named = dict(team_id=team, sandbox_id=sandbox, name=name)

    def is_ours(item):
        return (present(item.snapshot_id) and item.team_id == team
                and item.source_sandbox_id == sandbox and item.name == name)

    before = await calls.call("Snapshot.list", stage="preflight-owned-snapshot",
                              check=lambda rows: require(rows == []), **named)
    if before != []:
        raise RuntimeError("could not confirm the requested snapshot was absent")
    result = await calls.call("Snapshot.create", stage="create-owned-snapshot", request_timeout=300,
                              check=lambda result: require(is_ours(result.snapshot)), **named)
    snapshot_id = result.snapshot.snapshot_id if result is not None else None
    try:
        # A timed-out write can still create an object. Never submit Create a second time.
        for delay in (0, 2, 5, 10, 20, 30):
            if delay:
                await asyncio.sleep(delay)
            matches = await calls.call("Snapshot.list", stage="reconcile-owned-snapshot", **named)
            owned = [item.snapshot_id for item in matches or [] if is_ours(item)]
            if len(owned) == 1 and (snapshot_id is None or owned[0] == snapshot_id):
                snapshot_id = owned[0]
                break
        else:
            raise RuntimeError("could not independently list the named test snapshot")
        await calls.call("Snapshot.get_info", team_id=team, snapshot_id=snapshot_id,
                         stage="owned-snapshot-read", check=lambda resp: require(
                             is_ours(resp.snapshot) and resp.snapshot.snapshot_id == snapshot_id))
    finally:
        if snapshot_id is not None:
            await calls.call("Snapshot.delete", team_id=team, snapshot_id=snapshot_id,
                             stage="delete-owned-snapshot")
            if not await verify_absent(calls, "Snapshot.get_info", team_id=team, snapshot_id=snapshot_id):
                raise RuntimeError("independent snapshot deletion check failed")
            await calls.call("Snapshot.list", stage="confirm-snapshot-delete-list",
                             check=lambda rows: require(rows == []), **named)


async def main(options):
    client = AgentSandbox(endpoint=options.endpoint, request_timeout=15)
    with options.report.open("x", encoding="utf-8") as report:
        calls = Calls(client, options.direction, report)
        if options.owned_team:
            await owned_team(calls)
        elif options.owned_snapshot:
            await owned_snapshot(calls)
        else:
            await reads(calls)
        return 1 if calls.failed else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    writes = parser.add_mutually_exclusive_group()
    writes.add_argument("--owned-team", action="store_true", help="exercise a fresh disposable Team and quota")
    writes.add_argument("--owned-snapshot", action="store_true", help="test a snapshot of the designated owned sandbox")
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--direction", choices=("sync", "async"), required=True)
    parser.add_argument("--report", required=True, type=Path)
    raise SystemExit(asyncio.run(main(parser.parse_args())))
