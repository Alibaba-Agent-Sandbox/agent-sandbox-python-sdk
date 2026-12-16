"""Exercise installed SDK methods on an explicitly selected real POP endpoint.

Run with the official Alibaba Cloud credential chain already configured.
Use SDK_ACCEPTANCE_READ_TEAM_ID for read-only checks. JSON lines contain
operation names and outcomes, never credentials, IDs, headers or raw payloads.
For --owned-snapshot, set SDK_ACCEPTANCE_OWNED_TEAM_ID, SDK_ACCEPTANCE_OWNED_SANDBOX_ID
and SDK_ACCEPTANCE_SNAPSHOT_NAME to a disposable running MicroVM sandbox under a
named Team and a new snapshot name. Keep the sandbox running until the test exits.
For --owned-template, set SDK_ACCEPTANCE_OWNED_TEAM_ID and SDK_ACCEPTANCE_TEMPLATE_IMAGE
to a test Team and a service-accessible second-generation Linux image.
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
    AgentSandbox, CloudApiError, CloudResponseContractError, PreviewUnsupportedError,
    UNSET, __version__,
)
from agent_sandbox_sdk._preview_keys import PreviewTeamKeys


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
        if verdict in {"CLOUD_ERROR", "RESPONSE_CONTRACT_ERROR", "ASSERTION_OR_CLIENT_ERROR",
                       "PREVIEW_REFUSAL", "UNEXPECTED_PRESENT"}:
            self.failed = True
        print(json.dumps({"version": __version__, "direction": self.direction,
                          "action": self.actions[method], "method": method, "stage": stage,
                          "verdict": verdict, **fields}, sort_keys=True), file=self.report, flush=True)

    async def call(self, method, *, check=None, stage="read", want_missing=False, require_item=False, **params):
        self.absent = False
        group, name = method.split(".")
        if self.direction == "async":
            group = "Async" + group
        metadata = None
        try:
            result = await resolve(getattr(getattr(self.client, group), name)(**params))
            if name == "list":
                page = result
                while True:
                    result = await resolve(page.next_items())
                    metadata = page.last_metadata
                    require(200 <= metadata.status_code < 300)
                    require(isinstance(result, list))
                    if getattr(page.last_result, "next_token", UNSET) is None:
                        require(page.next_token is None and page.has_next is False)
                    if result or not require_item:
                        break
                    # A page containing only non-default sizes may have no public templates.
                    self.record(method, "EMPTY_PAGE", stage, http=metadata.status_code)
                    if not page.has_next:
                        self.failed = True
                        return []
            else:
                metadata = result.api_metadata
                require(200 <= metadata.status_code < 300)
            if check is not None:
                check(result)
            verdict = "EMPTY_PAGE" if name == "list" and not result else "PASS"
            if want_missing:
                verdict = "UNEXPECTED_PRESENT" if stage == "absent-fixture" else "STILL_PRESENT"
            self.record(method, verdict, stage, http=metadata.status_code)
            return result
        except PreviewUnsupportedError:
            self.record(method, "PREVIEW_REFUSAL", stage)
        except CloudResponseContractError as exc:
            field = exc.field_path if re.fullmatch(r"[\w.$\[\]]{1,100}", exc.field_path) else "<field>"
            self.record(method, "RESPONSE_CONTRACT_ERROR", stage, http=exc.status_code, field=field)
        except CloudApiError as exc:
            code = exc.code if isinstance(exc.code, str) and re.fullmatch(r"[A-Za-z.0-9_-]{1,70}", exc.code) else None
            status = exc.status_code if isinstance(exc.status_code, int) else None
            # An unknown action, permission error or failed request does not prove deletion.
            not_found = {
                "Snapshot.get_info": {"SnapshotNotFound"},
                "Volume.get_info": {"VolumeNotFound"},
                "Template.get_info": {"TemplateNotFound", "ResourceNotFound.Template"},
            }
            missing = code in not_found.get(method, set())
            self.absent = missing and status == 404
            verdict = "CLOUD_ERROR"
            if want_missing and self.absent:
                verdict = "NEGATIVE_NOT_FOUND" if stage == "absent-fixture" else "CONFIRMED_ABSENT"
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
    if not team_id:
        resolver = PreviewTeamKeys(calls.client)
        page = (await resolver.list_teams_async(page_number=1) if calls.direction == "async"
                else resolver.list_teams(page_number=1))
        teams = page["teams"]
        if not teams:
            raise RuntimeError("Read-only checks need a visible Team")
        team_id = teams[0].get("teamID")
    require(present(team_id))
    for group, result_field, key in (
        ("Volume", "volume", "volume_id"),
        ("Template", "template", "template_id"),
        ("Snapshot", "snapshot", "snapshot_id"),
    ):
        items = await calls.call(f"{group}.list", check=valid_items(key), require_item=group == "Template",
                                 team_id=team_id, max_results=1)
        if items == [] and group in {"Volume", "Snapshot"}:
            negative_args = {key: uuid.uuid4().hex, "team_id": team_id}
            await calls.call(f"{group}.get_info", stage="absent-fixture", want_missing=True, **negative_args)
        if items:
            item = items[0]
            expected = getattr(item, key)
            owner = getattr(item, "team_id", UNSET)
            if not present(owner):
                continue
            arguments = {"team_id": owner, key: expected}

            def same_identity(response):
                require(getattr(getattr(response, result_field), key) == expected)

            await calls.call(f"{group}.get_info", check=same_identity, **arguments)
    await calls.call("Sandbox.list", team_id=team_id, max_results=1, check=valid_items("sandbox_id"))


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


async def owned_template(calls):
    team, image = (os.environ[key] for key in ("SDK_ACCEPTANCE_OWNED_TEAM_ID", "SDK_ACCEPTANCE_TEMPLATE_IMAGE"))
    name = "sdk-g2-" + uuid.uuid4().hex[:12]
    tags = [{"tag_key": "sdk-reviewed", "tag_value": name}]
    filtered = {"team_id": team, "resource_tags": tags, "max_results": 2}

    def matches(row):
        return row.name == name and row.team_id == team and row.template_type in (UNSET, "default")

    if await calls.call("Template.list", stage="preflight", **filtered) != []:
        raise RuntimeError("could not verify the new template tag was unused")
    template_id = receipt_id = None
    try:
        result = await calls.call("Template.create", stage="create-owned", team_id=team, name=name,
                                  resource_tags=tags, build_config={"image": image, "os_type": "linux-amd64"},
                                  runtime_config={"memory_size": 2048})
        if result is not None:
            receipt_id = result.template.template_id
        for delay in (0, 2, 4, 8, 15, 30, 60):
            await asyncio.sleep(delay)
            rows = await calls.call("Template.list", stage="find-created", **filtered)
            if rows and len(rows) == 1 and matches(rows[0]):
                row = rows[0]
                template_id = row.template_id
                require(receipt_id is None or receipt_id == template_id)
                if row.status.state == "ready":
                    break
                require(row.status.state != "error")
        else:
            raise RuntimeError("the tagged template did not become ready")
        args = {"team_id": team, "template_id": template_id}
        initial = await calls.call("Template.get_info", **args)
        require(matches(initial.template) and initial.template.runtime_config.memory_size == 2048)
        updated = await calls.call("Template.update", stage="update-owned", runtime_config={"memory_size": 3072}, **args)
        require(updated.template.template_id == template_id)
        after = await calls.call("Template.get_info", stage="check-update", **args)
        require(matches(after.template) and after.template.runtime_config.memory_size == 3072)
        require(any(t.tag_key == "sdk-reviewed" and t.tag_value == name for t in after.template.resource_tags))
    finally:
        if template_id is None:
            remaining = await calls.call("Template.list", stage="reconcile-create", **filtered)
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
            if not (current is not None and matches(current.template) and current.template.template_id == template_id
                    and isinstance(current.template.resource_tags, list)
                    and any(t.tag_key == "sdk-reviewed" and t.tag_value == name for t in current.template.resource_tags)):
                raise RuntimeError("template cleanup unconfirmed: detail did not verify the ID, Team, name and tag")
            await calls.call("Template.delete", stage="delete-owned", **args)
            if not await verify_absent(calls, "Template.get_info", **args):
                raise RuntimeError("template deletion was not confirmed")
            require(await calls.call("Template.list", stage="confirm-delete-list", **filtered) == [])


async def verify_restored_file(calls, team, source_id, selector, filename, expected):
    resource = calls.client.AsyncSandbox if calls.direction == "async" else calls.client.Sandbox
    marker = uuid.uuid4().hex
    receipt_id = None
    owned_id = None
    submitted = True

    def marked(info):
        return info.sandbox_id != source_id and isinstance(info.metadata, dict) and info.metadata.get("sdkRestore") == marker

    async def find():
        for delay in (0, 1, 2, 4, 8, 12):
            if delay:
                await asyncio.sleep(delay)
            pages = resource.list(team_id=team, state=["running", "paused", "snapshotting", "snapshot_failed", "terminated"])
            ids = set()
            while pages.has_next:
                ids.update(row.sandbox_id for row in await resolve(pages.next_items()) if marked(row))
            if ids:
                require(len(ids) == 1)
                return ids.pop()
        raise RuntimeError("could not identify this restore in the Team; do not repeat create")

    try:
        try:
            restored = await resolve(resource.create(team_id=team, **selector,
                timeout=300, metadata={"sdkRestore": marker}, network={"allow_public_traffic": False}))
        except CloudApiError as error:
            if error.status_code in {400, 401, 403, 404, 409, 422}:
                submitted = False
            raise
        receipt_id = restored.sandbox_id
        detail = await resolve(resource.get_info(receipt_id, team_id=team))
        require(marked(detail) and detail.sandbox_id == receipt_id)
        owned_id = receipt_id
        observed = await resolve(restored.files.read(filename, format="bytes", request_timeout=15))
        require(bytes(observed) == expected)
        calls.record("Sandbox.create", "PASS", "restored-file", http=restored.result.api_metadata.status_code,
                     selector=next(iter(selector)), request_id_returned=present(restored.result.api_metadata.request_id),
                     separate_instance=True, read_type=type(observed).__name__, byte_count=len(observed))
    finally:
        if submitted:
            # An uncertain create can allocate a copy. Never delete the source or
            # a sandbox identified only by an unverified receipt.
            if owned_id is None:
                owned_id = await find()
            current = await resolve(resource.get_info(owned_id, team_id=team))
            require(current.sandbox_id == owned_id and marked(current))
            deleted = await resolve(resource.kill(owned_id, team_id=team))
            try:
                await resolve(resource.get_info(owned_id, team_id=team))
            except CloudApiError as error:
                # RAM key lookup can fail before the sandbox gateway receives the GET.
                if error.status_code != 404 or error.code not in (UNSET, None, "", 404, "404", "SandboxNotFound"):
                    raise
            else:
                raise RuntimeError("restored copy remains visible after deletion")
            calls.record("Sandbox.kill", "PASS", "deleted-restored-copy", http=deleted.api_metadata.status_code,
                         independent_get=404, selector=next(iter(selector)))
            require(receipt_id is None or receipt_id == owned_id)
    return owned_id


async def owned_snapshot(calls, restore_file=None):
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
    if restore_file is not None:
        resolver = PreviewTeamKeys(calls.client)
        details = await resolver.team_async(team) if calls.direction == "async" else resolver.team(team)
        team_name = details.get("teamName")
        require(details.get("teamID") == team and present(team_name))
        resource = calls.client.AsyncSandbox if calls.direction == "async" else calls.client.Sandbox
        source = await resolve(resource.connect(sandbox, team_id=team, timeout=900))
        require(source.sandbox_id == sandbox)
        expected = bytes(await resolve(source.files.read(restore_file, format="bytes", request_timeout=15)))
        require(bool(expected))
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
        # The create receipt alone does not establish an available snapshot.
        for delay in (0, 1, 2, 4, 8, 15, 30, 30):
            if delay:
                await asyncio.sleep(delay)
            detail = await calls.call("Snapshot.get_info", team_id=team, snapshot_id=snapshot_id,
                                      stage="owned-snapshot-read", check=lambda resp: require(
                                          is_ours(resp.snapshot) and resp.snapshot.snapshot_id == snapshot_id))
            if detail is None:
                raise RuntimeError("could not read the owned snapshot")
            state = detail.snapshot.status
            if isinstance(state, str) and state.lower() == "available":
                listed = await calls.call("Snapshot.list", stage="confirm-available-snapshot", **named)
                if any(is_ours(item) and item.snapshot_id == snapshot_id and item.status == state
                       for item in listed or []):
                    calls.record("Snapshot.get_info", "PASS", "available-in-detail-and-list",
                                 http=detail.api_metadata.status_code, state=state)
                    break
            if isinstance(state, str) and state.lower() in {"error", "failed"}:
                raise RuntimeError("owned snapshot reached a failed state")
        else:
            raise RuntimeError("owned snapshot was not available in detail and list within the polling window")
        if restore_file is not None:
            by_id = await verify_restored_file(calls, team, sandbox, {"snapshot_id": snapshot_id},
                                               restore_file, expected)
            by_name = await verify_restored_file(calls, team, sandbox, {"snapshot_name": f"{team_name}/{name}"},
                                                 restore_file, expected)
            require(by_id != by_name)
    finally:
        if snapshot_id is not None:
            current = await calls.call("Snapshot.get_info", stage="identify-before-delete", team_id=team,
                                       snapshot_id=snapshot_id)
            require(current is not None and is_ours(current.snapshot) and current.snapshot.snapshot_id == snapshot_id)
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
        if options.owned_template:
            await owned_template(calls)
        elif options.owned_snapshot:
            await owned_snapshot(calls, options.restore_file)
        else:
            await reads(calls)
        return 1 if calls.failed else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    writes = parser.add_mutually_exclusive_group()
    writes.add_argument("--owned-template", action="store_true", help="test an owned Gen2 template in the specified Team")
    writes.add_argument("--owned-snapshot", action="store_true", help="test a snapshot of the designated owned sandbox")
    parser.add_argument("--restore-file", help="with --owned-snapshot, verify the file after separately restoring by ID and by name")
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--direction", choices=("sync", "async"), required=True)
    parser.add_argument("--report", required=True, type=Path)
    options = parser.parse_args()
    if options.restore_file is not None and (not options.owned_snapshot or not options.restore_file.startswith("/")):
        parser.error("--restore-file requires --owned-snapshot and an absolute Sandbox path")
    raise SystemExit(asyncio.run(main(options)))
