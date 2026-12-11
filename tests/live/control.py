"""Exercise installed SDK methods on an explicitly selected real POP endpoint.

Run with the official Alibaba Cloud credential chain already configured. With
--owned-team, the script also creates a uniquely named Team, tests only that
Team and its quota, and independently verifies deletion. JSON lines contain
operation names and outcomes, never credentials, IDs, headers or raw payloads.
For --owned-snapshot, set SDK_ACCEPTANCE_OWNED_TEAM_ID, SDK_ACCEPTANCE_OWNED_SANDBOX_ID
and SDK_ACCEPTANCE_SNAPSHOT_NAME to a disposable running MicroVM sandbox under a
named Team and a new snapshot name. Keep the sandbox running until the test exits.
For --owned-template, set SDK_ACCEPTANCE_OWNED_TEAM_ID and SDK_ACCEPTANCE_TEMPLATE_IMAGE
to a test Team and a service-accessible second-generation Linux image.
"""

import argparse
import asyncio
from contextlib import asynccontextmanager
import csv
from datetime import datetime, timedelta, timezone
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
        self.incomplete = False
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

    async def call(self, method, *, check=None, stage="read", want_missing=False,
                   all_pages=False, allow_propagation=False, **params):
        self.absent = False
        self.definitive_rejection = False
        group, name = method.split(".")
        if self.direction == "async":
            group = "Async" + group
        metadata = None
        try:
            result = await resolve(getattr(getattr(self.client, group), name)(**params))
            if name == "list":
                page = result
                result = await resolve(page.next_items())
                while all_pages and page.has_next:
                    result.extend(await resolve(page.next_items()))
                metadata = page.last_metadata
                require(isinstance(result, list))
                if getattr(page.last_result, "next_token", UNSET) is None:
                    require(page.next_token is None and page.has_next is False)
            else:
                metadata = result.api_metadata
            require(200 <= metadata.status_code < 300)
            if name != "list" or method == "Sandbox.list":
                require(present(metadata.request_id))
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
            self.record(method, verdict, stage, http=metadata.status_code,
                        request_id_present=present(metadata.request_id), **extra)
            return result
        except CloudResponseContractError as exc:
            field = exc.field_path if re.fullmatch(r"[\w.$\[\]]{1,100}", exc.field_path) else "<field>"
            self.record(method, "RESPONSE_CONTRACT_ERROR", stage, http=exc.status_code, field=field,
                        request_id_present=present(exc.request_id))
        except CloudApiError as exc:
            code = exc.code if isinstance(exc.code, str) and re.fullmatch(r"[A-Za-z.0-9_-]{1,70}", exc.code) else None
            status = exc.status_code if isinstance(exc.status_code, int) else None
            self.definitive_rejection = (status is not None and 400 <= status < 500 and status not in (408, 429)
                                         and code not in {"IdempotencyInProgress", "IdempotencyOutcomeUnknown"})
            # An unknown action, permission error or failed request does not prove deletion.
            not_found = {
                "Team.get_info": {"TeamNotFound", "ResourceNotFound.Team"},
                "Quota.get_info": {"ResourceQuotaNotFound", "QuotaNotFound"},
                "Snapshot.get_info": {"SnapshotNotFound"},
                "Volume.get_info": {"VolumeNotFound"},
                "Template.get_info": {"TemplateNotFound", "ResourceNotFound.Template"},
                "ApiKey.get_info": {"ApiKeyNotFound", "ResourceNotFound.ApiKey"},
                "Sandbox.get_info": {"SandboxNotFound", "ResourceNotFound.Sandbox"},
            }
            missing = code in not_found.get(method, set())
            self.absent = missing and status == 404
            verdict = "CLOUD_ERROR"
            if want_missing and self.absent:
                verdict = "NEGATIVE_NOT_FOUND" if stage == "absent-fixture" else "CONFIRMED_ABSENT"
            elif allow_propagation and self.absent:
                verdict = "AWAITING_VISIBILITY"
            self.record(method, verdict, stage, http=status, code=code, request_id_present=present(exc.request_id))
        except Exception as exc:
            self.record(method, "ASSERTION_OR_CLIENT_ERROR", stage, error=type(exc).__name__,
                        http=getattr(metadata, "status_code", None),
                        request_id_present=present(getattr(metadata, "request_id", None)))
        return None


# A successful list can be empty. Nonempty pages must carry usable identities.
def valid_items(key):
    return lambda rows: require(all(present(getattr(item, key)) for item in rows))


async def reads(calls, *, all_reads=False):
    team_id = os.environ.get("SDK_ACCEPTANCE_READ_TEAM_ID")
    template_id = os.environ.get("SDK_ACCEPTANCE_READ_TEMPLATE_ID")
    if template_id and not team_id:
        raise ValueError("SDK_ACCEPTANCE_READ_TEMPLATE_ID requires SDK_ACCEPTANCE_READ_TEAM_ID")
    if all_reads and not team_id:
        raise ValueError("--all-reads requires SDK_ACCEPTANCE_READ_TEAM_ID")
    teams = await calls.call("Team.list", max_results=1, check=valid_items("team_id"))
    team_id = team_id or (teams[0].team_id if teams else None)
    if team_id:
        await calls.call("Team.get_info", team_id=team_id,
                         check=lambda result: require(result.team.team_id == team_id))
    for group, field, key, scoped in (
        ("Quota", "quota", "tag_value", False),
        ("ApiKey", "api_key", "api_key_id", True),
        ("Volume", "volume", "volume_id", True),
        ("Snapshot", "snapshot", "snapshot_id", True),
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
        elif items or all_reads:
            fixture = os.environ.get("SDK_ACCEPTANCE_READ_" + key.upper()) if all_reads else None
            identity = fixture or (getattr(items[0], key) if items else None)
            if identity is None:
                calls.incomplete = True
                await calls.call(group + ".get_info", stage="absent-fixture", want_missing=True,
                                 **scope, **{key: str(uuid.uuid4())})
                continue

            def same_identity(response):
                obj = getattr(response, field) if field else response
                require(getattr(obj, key) == identity)
                owner = getattr(obj, "team_id", UNSET)
                if scoped and owner is not UNSET:
                    require(owner == team_id)

            await calls.call(group + ".get_info", check=same_identity, **scope, **{key: identity})

    if template_id and not all_reads:
        def same_template(result):
            item = result.template
            require(item.template_id == template_id and item.team_id in (team_id, UNSET))

        await calls.call("Template.get_info", stage="known-template-read", team_id=team_id,
                         template_id=template_id, check=same_template)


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


async def confirm_empty_list(calls, method, **filters):
    for delay in (0, 1, 2, 4, 8):
        if delay:
            await asyncio.sleep(delay)
        remaining = await calls.call(method, stage="confirm-delete-list", all_pages=True, **filters)
        if remaining == []:
            return
        if remaining is None:
            break
    raise RuntimeError(f"{method} deletion unconfirmed by filtered list")


async def confirm_team_deleted(calls, team_id, name):
    if not await verify_absent(calls, "Team.get_info", team_id=team_id):
        raise RuntimeError("Team deletion unconfirmed by ID")
    await confirm_empty_list(calls, "Team.list", name=name, max_results=10)


async def find_owned_quota(client, direction, team_id):
    quota = client.AsyncQuota if direction == "async" else client.Quota
    for delay in (0, 1, 2, 4, 8):
        if delay:
            await asyncio.sleep(delay)
        page = quota.list(max_results=100)
        while page.has_next:
            for item in await resolve(page.next_items()):
                if item.tag_value == team_id:
                    require(item.cpu == 0 and item.memory_size == 0 and item.instance_count == 0)
                    return page.last_metadata
    raise AssertionError("the owned Team's quota was not listed")


async def owned_team(calls):
    marker = "sdktest-" + uuid.uuid4().hex[:14]
    changed = marker + "-updated"
    before = await calls.call("Team.list", name=marker, max_results=10, stage="before-create", all_pages=True,
                              check=lambda rows: require(all(item.name == marker for item in rows)))
    if before != []:
        raise RuntimeError("could not confirm the new Team name was unused")
    team_id = None
    quota_written = False
    preserve_team = False

    def ours(team, identity):
        return team.team_id == identity and team.name == marker and team.description == marker

    def expected_quota(quota):
        return quota.tag_value == team_id and quota.cpu == quota.memory_size == quota.instance_count == 0

    try:
        created = await calls.call("Team.create", name=marker, description=marker, stage="create-owned",
                                   check=lambda r: require(r.team.name == marker and present(r.team.team_id)))
        if created is None and calls.definitive_rejection:
            raise RuntimeError("the service rejected creation of the test Team")
        receipt_id = created.team.team_id if created is not None else None
        if present(receipt_id):
            current = await calls.call("Team.get_info", team_id=receipt_id, stage="read-created", allow_propagation=True)
            if current is not None and ours(current.team, receipt_id):
                team_id = receipt_id
        if team_id is None:
            for delay in (0, 1, 2, 4, 8):
                if delay:
                    await asyncio.sleep(delay)
                matches = await calls.call("Team.list", name=marker, max_results=10, all_pages=True, stage="reconcile-create")
                require(matches is not None)
                owned = [item.team_id for item in matches if present(item.team_id) and ours(item, item.team_id)]
                if owned:
                    require(len(owned) == 1)
                    current = await calls.call("Team.get_info", team_id=owned[0], stage="confirm-identity", allow_propagation=True)
                    if current is not None and ours(current.team, owned[0]):
                        team_id = owned[0]
                        break
            require(team_id is not None and receipt_id in (None, team_id))
        updated = await calls.call("Team.update", team_id=team_id, description=changed, stage="update-owned",
                                   check=lambda r: require(r.team.team_id == team_id and r.team.description == changed))
        require(updated is not None)
        verified = await calls.call("Team.get_info", team_id=team_id, stage="read-updated",
                                    check=lambda r: require(r.team.team_id == team_id and r.team.description == changed))
        require(verified is not None)
        await calls.call("Quota.get_info", team_id=team_id, stage="preflight-owned-quota", want_missing=True)
        if not calls.absent:
            preserve_team = True
            raise RuntimeError("could not confirm an empty quota on the new Team; quota writes were not exercised")
        # Zero reserves no instance capacity from the other teams of the account.
        updated = await calls.call("Quota.update", team_id=team_id, cpu=0, memory_size=0, instance_count=0,
                                   stage="update-owned", check=lambda r: require(expected_quota(r.quota)))
        if updated is None:
            await calls.call("Quota.get_info", team_id=team_id, stage="reconcile-quota", want_missing=True)
            preserve_team = not calls.absent
            raise RuntimeError("the quota update was not confirmed")
        quota_written = True
        verified = await calls.call("Quota.get_info", team_id=team_id, stage="read-updated")
        require(verified is not None and expected_quota(verified.quota))
        meta = await find_owned_quota(calls.client, calls.direction, team_id)
        calls.record("Quota.list", "PASS", "owned-zero-quota-listed", http=meta.status_code,
                     request_id_present=present(meta.request_id))
    finally:
        if preserve_team:
            calls.record("Quota.get_info", "CLEANUP_REQUIRES_REVIEW", "preserve-team-and-quota", test_team_name=marker)
        if team_id is not None and not preserve_team:
            detail = await calls.call("Team.get_info", team_id=team_id, stage="identify-before-delete")
            require(detail is not None and detail.team.team_id == team_id and detail.team.name == marker
                    and detail.team.description in (marker, changed))
            if quota_written:
                confirmed = await calls.call("Quota.get_info", team_id=team_id, stage="identify-before-delete")
                require(confirmed is not None and expected_quota(confirmed.quota))
                await calls.call("Quota.delete", team_id=team_id, stage="delete-owned")
                if not await verify_absent(calls, "Quota.get_info", team_id=team_id):
                    raise RuntimeError("independent test quota deletion check failed")
            else:
                await calls.call("Quota.get_info", team_id=team_id, stage="confirm-empty-before-team-delete", want_missing=True)
                require(calls.absent)
            await calls.call("Team.delete", team_id=team_id, stage="delete-owned")
            await confirm_team_deleted(calls, team_id, marker)


async def owned_template(calls):
    team = os.environ.get("SDK_ACCEPTANCE_OWNED_TEAM_ID")
    image = os.environ.get("SDK_ACCEPTANCE_TEMPLATE_IMAGE")
    if not present(team) or not present(image):
        raise ValueError("A test Team and a service-accessible template image are required")
    name = "sdk-g2-" + uuid.uuid4().hex[:12]
    tags = [{"tag_key": "sdk-reviewed", "tag_value": name}]
    filtered = {"team_id": team, "resource_tags": tags, "max_results": 2}

    def matches(row):
        return (row.name == name and row.team_id == team
                and row.template_type in ("default", UNSET)
                and isinstance(row.resource_tags, list)
                and any(tag.tag_key == "sdk-reviewed" and tag.tag_value == name for tag in row.resource_tags))

    if await calls.call("Template.list", stage="preflight", all_pages=True, **filtered) != []:
        raise RuntimeError("could not verify the new template tag was unused")
    template_id = receipt_id = None
    reconcile = True
    try:
        result = await calls.call("Template.create", stage="create-owned", team_id=team, name=name, template_type="default",
                                  resource_tags=tags, build_config={"image": image, "os_type": "linux-amd64"},
                                  runtime_config={"cpu": 2, "memory_size": 2048})
        if result is None and calls.definitive_rejection:
            reconcile = False
            raise RuntimeError("the service rejected creation of the test template")
        if result is not None:
            receipt_id = result.template.template_id
        for delay in (0, 2, 4, 8, 15, 30, 60):
            await asyncio.sleep(delay)
            rows = await calls.call("Template.list", stage="find-created", all_pages=True, **filtered)
            if rows and len(rows) == 1 and matches(rows[0]):
                row = rows[0]
                template_id = row.template_id
                require(receipt_id is None or receipt_id == template_id)
                if row.status.state == "ready":
                    break
                require(row.status.state not in {"error", "updateFailed"})
        else:
            raise RuntimeError("the tagged template did not become ready")
        args = {"team_id": team, "template_id": template_id}
        initial = await calls.call("Template.get_info", **args)
        require(matches(initial.template) and initial.template.runtime_config.memory_size == 2048)
        updated = await calls.call("Template.update", stage="update-owned", runtime_config={"memory_size": 3072}, **args)
        require(updated.template.template_id == template_id)
        for delay in (0, 1, 2, 4, 8, 15, 30, 60):
            await asyncio.sleep(delay)
            after = await calls.call("Template.get_info", stage="check-update", **args)
            require(after is not None and matches(after.template) and after.template.template_id == template_id)
            require(after.template.status.state not in {"error", "updateFailed"})
            if after.template.status.state == "ready" and after.template.runtime_config.memory_size == 3072:
                break
        else:
            raise RuntimeError("updated test template did not become ready with the requested memory")
    finally:
        if template_id is None and reconcile:
            remaining = await calls.call("Template.list", stage="reconcile-create", all_pages=True, **filtered)
            if remaining and len(remaining) == 1 and matches(remaining[0]):
                template_id = remaining[0].template_id
            elif (remaining is None or remaining == []) and present(receipt_id):
                # The receipt only identifies a candidate. Its detail must
                # establish the Team, physical ID, random name and unique tag.
                template_id = receipt_id
            else:
                raise RuntimeError("test template ownership or cleanup remains unconfirmed")
        if template_id:
            args = {"team_id": team, "template_id": template_id}
            current = await calls.call("Template.get_info", stage="identify-before-delete", **args)
            if not (current is not None and matches(current.template) and current.template.template_id == template_id):
                raise RuntimeError("template cleanup unconfirmed: detail did not verify the ID, Team, name and tag")
            await calls.call("Template.delete", stage="delete-owned", **args)
            if not await verify_absent(calls, "Template.get_info", **args):
                raise RuntimeError("template deletion was not confirmed")
            await confirm_empty_list(calls, "Template.list", **filtered)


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

    before = await calls.call("Snapshot.list", stage="preflight-owned-snapshot", all_pages=True,
                              check=lambda rows: require(rows == []), **named)
    if before != []:
        raise RuntimeError("could not confirm the requested snapshot was absent")
    result = await calls.call("Snapshot.create", stage="create-owned-snapshot", request_timeout=300,
                              check=lambda result: require(is_ours(result.snapshot)), **named)
    if result is None and calls.definitive_rejection:
        raise RuntimeError("the service rejected snapshot creation")
    receipt_id = result.snapshot.snapshot_id if result is not None else None
    snapshot_id = None

    def same_snapshot(response):
        require(is_ours(response.snapshot) and response.snapshot.snapshot_id == snapshot_id)

    try:
        # A timed-out write can still create an object. Never submit Create a second time.
        for delay in (0, 2, 5, 10, 20, 30):
            if delay:
                await asyncio.sleep(delay)
            matches = await calls.call("Snapshot.list", stage="reconcile-owned-snapshot", all_pages=True, **named)
            owned = [item.snapshot_id for item in matches or [] if is_ours(item)]
            if len(owned) > 1:
                raise RuntimeError("the marked snapshot is ambiguous")
            if len(owned) == 1:
                snapshot_id = owned[0]
                break
        else:
            if present(receipt_id):
                candidate = await calls.call("Snapshot.get_info", team_id=team, snapshot_id=receipt_id,
                                             stage="reconcile-by-receipt")
                if candidate and is_ours(candidate.snapshot) and candidate.snapshot.snapshot_id == receipt_id:
                    snapshot_id = receipt_id
            raise RuntimeError("could not independently list the named test snapshot")
        require(receipt_id in (None, snapshot_id))
        for delay in (0, 2, 4, 8, 16, 30, 30, 30):
            if delay:
                await asyncio.sleep(delay)
            current = await calls.call("Snapshot.get_info", team_id=team, snapshot_id=snapshot_id,
                                       stage="await-snapshot", check=same_snapshot, allow_propagation=True)
            if current is None and calls.absent:
                continue
            require(current is not None)
            state = current.snapshot.status
            if isinstance(state, str) and state.lower() == "available":
                calls.record("Snapshot.get_info", "PASS", "available", http=current.api_metadata.status_code,
                             request_id_present=present(current.api_metadata.request_id))
                break
            if isinstance(state, str) and state.lower() in {"failed", "error"}:
                raise RuntimeError("the service reported snapshot creation failed")
        else:
            raise RuntimeError("the owned snapshot did not become available")
    finally:
        if snapshot_id is not None:
            confirmed = await calls.call("Snapshot.get_info", team_id=team, snapshot_id=snapshot_id,
                                         stage="identify-before-delete", check=same_snapshot)
            require(confirmed is not None)
            await calls.call("Snapshot.delete", team_id=team, snapshot_id=snapshot_id,
                             stage="delete-owned-snapshot")
            if not await verify_absent(calls, "Snapshot.get_info", team_id=team, snapshot_id=snapshot_id):
                raise RuntimeError("independent snapshot deletion check failed")
            await confirm_empty_list(calls, "Snapshot.list", **named)


@asynccontextmanager
async def owned_named_resource(calls, group, team, name, create_options):
    field, id_field = {"Volume": ("volume", "volume_id"), "ApiKey": ("api_key", "api_key_id")}[group]
    scope = {"team_id": team}
    allowed_names = {name}
    names_seen = {name}

    async def listed(exact_name):
        rows = await calls.call(group + ".list", stage="identify-by-name", all_pages=True,
                                **scope, name=exact_name, max_results=100)
        require(rows is not None)
        return [row for row in rows if row.name == exact_name and row.team_id in (team, UNSET)]

    async def detail(identity, ready=None):
        for delay in (0, 1, 2, 4, 8):
            if delay:
                await asyncio.sleep(delay)
            result = await calls.call(group + ".get_info", stage="identify-owned", allow_propagation=True,
                                      **scope, **{id_field: identity})
            if result is None and calls.absent:
                continue
            require(result is not None)
            item = getattr(result, field)
            require(getattr(item, id_field) == identity and item.team_id in (team, UNSET) and item.name in allowed_names)
            if ready is None or ready(item):
                return item
        raise AssertionError("the owned resource did not reach its expected state")

    require(await listed(name) == [])
    identity = None
    reconcile = True
    try:
        created = await calls.call(group + ".create", stage="create-owned", **scope, name=name, **create_options)
        if created is None and calls.definitive_rejection:
            reconcile = False
        require(created is not None)
        item = getattr(created, field)
        require(present(getattr(item, id_field)) and item.name in (name, UNSET) and item.team_id in (team, UNSET))
        candidate = getattr(item, id_field)
        await detail(candidate)
        identity = candidate
        yield item, {**scope, id_field: identity}, allowed_names, detail
    finally:
        if reconcile:
            if identity is None:
                # A malformed or lost create receipt may follow an accepted write. Recover by exact unique name.
                for delay in (0, 1, 2, 4, 8):
                    if delay:
                        await asyncio.sleep(delay)
                    found = await listed(name)
                    if found:
                        require(len(found) == 1 and present(getattr(found[0], id_field)))
                        identity = getattr(found[0], id_field)
                        break
                require(identity is not None)
            row = await detail(identity)
            names_seen.add(row.name)
            args = {**scope, id_field: identity}
            if group == "ApiKey" and row.status != "inactive":
                require(await calls.call("ApiKey.update", stage="deactivate-owned", **args, status="inactive") is not None)
                await detail(identity, lambda item: item.status == "inactive")
            await calls.call(group + ".delete", stage="delete-owned", **args)
            require(await verify_absent(calls, group + ".get_info", **args))
            for exact_name in names_seen:
                await confirm_empty_list(calls, group + ".list", name=exact_name, max_results=100, **scope)


async def owned_key(calls):
    team = os.environ["SDK_ACCEPTANCE_OWNED_TEAM_ID"]
    name = "sdkkey-" + uuid.uuid4().hex[:14]
    expire = (datetime.now(timezone.utc) + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    async with owned_named_resource(calls, "ApiKey", team, name, {"expire_time": expire}) as fixture:
        key, scope, allowed_names, detail = fixture
        original = key.api_key_value
        require(present(original) and "*" not in original)
        changed = name + "-renamed"
        allowed_names.add(changed)
        updated = await calls.call("ApiKey.update", stage="rename-owned", **scope, name=changed)
        require(updated is not None and updated.api_key.api_key_id == key.api_key_id)
        await detail(key.api_key_id, lambda item: item.name == changed and item.status == "active")
        def fresh_key(result):
            value = result.api_key.api_key_value
            require(result.api_key.api_key_id == key.api_key_id and present(value) and "*" not in value and value != original)
        reset = await calls.call("ApiKey.reset", stage="rotate-owned", check=fresh_key, **scope)
        require(reset is not None)
        await detail(key.api_key_id, lambda item: item.name == changed and item.status == "active")


async def owned_volume(calls):
    team = os.environ["SDK_ACCEPTANCE_OWNED_TEAM_ID"]
    bucket, endpoint = os.environ["SDK_ACCEPTANCE_OSS_BUCKET"], os.environ["SDK_ACCEPTANCE_OSS_ENDPOINT"]
    prefix = os.getenv("SDK_ACCEPTANCE_OSS_PREFIX", "/").rstrip("/")
    name = "sdkvol-" + uuid.uuid4().hex[:14]
    initial = {"bucket_name": bucket, "endpoint": endpoint, "bucket_path": f"{prefix}/{name}/initial/", "read_only": True}
    changed = {**initial, "bucket_path": f"{prefix}/{name}/updated/"}

    def matches(row, config):
        return all(getattr(row.oss_volume_config, key, UNSET) == value for key, value in config.items())

    async with owned_named_resource(calls, "Volume", team, name, {"oss_volume_config": initial}) as fixture:
        volume, scope, _, detail = fixture
        await detail(volume.volume_id, lambda item: matches(item, initial))
        updated = await calls.call("Volume.update", stage="update-owned", **scope, oss_volume_config=changed)
        require(updated is not None and updated.volume.volume_id == volume.volume_id)
        await detail(volume.volume_id, lambda item: matches(item, changed))


async def main(options):
    if getattr(options, "owned_api_key", False) and not getattr(options, "confirm_long_lived_key_changes", False):
        raise ValueError("--owned-api-key requires --confirm-long-lived-key-changes")
    client = AgentSandbox(endpoint=options.endpoint, request_timeout=15)
    with options.report.open("x", encoding="utf-8") as report:
        calls = Calls(client, options.direction, report)
        if options.owned_team:
            await owned_team(calls)
        elif options.owned_template:
            await owned_template(calls)
        elif options.owned_snapshot:
            await owned_snapshot(calls)
        elif getattr(options, "owned_api_key", False):
            await owned_key(calls)
        elif getattr(options, "owned_volume", False):
            await owned_volume(calls)
        else:
            await reads(calls, all_reads=options.all_reads)
        if calls.failed:
            return 1
        return 2 if calls.incomplete else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    writes = parser.add_mutually_exclusive_group()
    writes.add_argument("--owned-team", action="store_true", help="exercise a fresh disposable Team and quota")
    writes.add_argument("--owned-template", action="store_true", help="create, update and delete a disposable second-generation template")
    writes.add_argument("--owned-snapshot", action="store_true", help="test a snapshot of the designated owned sandbox")
    writes.add_argument("--all-reads", action="store_true", help="exercise all seven list and detail pairs")
    writes.add_argument("--owned-api-key", action="store_true", help="create and rotate a disposable Key in the test Team")
    writes.add_argument("--owned-volume", action="store_true", help="exercise a disposable read-only OSS volume")
    parser.add_argument("--confirm-long-lived-key-changes", action="store_true", help="authorize changes to this run's Key")
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--direction", choices=("sync", "async"), required=True)
    parser.add_argument("--report", required=True, type=Path)
    raise SystemExit(asyncio.run(main(parser.parse_args())))
