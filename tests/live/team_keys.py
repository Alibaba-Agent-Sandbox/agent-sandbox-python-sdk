"""Test long-lived preview Team keys on a newly created, exclusively owned Team."""

import argparse
import asyncio
import hmac
import inspect
import json
import re
import time
import uuid
from pathlib import Path

from agent_sandbox_sdk import UNSET, AgentSandbox, CloudApiError, __version__


AUTO_KEY_NAME = "agent-sandbox-sdk-preview"


async def resolve(value):
    return await value if inspect.isawaitable(value) else value


async def items(pages):
    rows = []
    while pages.has_next:
        rows.extend(await resolve(pages.next_items()))
    return rows


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def public_fields(values, rules):
    fields = {}
    for field, allowed, replacement in rules:
        value = values.get(field, UNSET)
        if value is UNSET:
            continue
        if value is None or (isinstance(value, str) and (value == "" or value in allowed)):
            fields[field] = value
        else:
            fields[field] = replacement
    return fields


def key_fields(values, fixture_names):
    return public_fields(values, [
        ("api_key_id", (), "<key-id>"),
        ("team_id", (), "<team-id>"),
        ("api_key_name", fixture_names, "<key-name>"),
        ("status", ("active", "inactive", "disabled", "expired"), "<status>"),
        ("api_key_value", (), "<redacted>"),
    ])


def key_return(result, fixture_names):
    """Project one returned SDK model. Free text and transport headers may contain credentials."""
    output = public_fields(vars(result), [
        ("code", ("200", "201", "202", "204"), "<code>"),
        ("message", ("success", "Success", "OK"), "<message>"),
        ("request_id", (), "<request-id>"),
    ])
    output["api_metadata"] = {"status_code": result.api_metadata.status_code}
    key = getattr(result, "api_key", UNSET)
    if key is not UNSET:
        output["api_key"] = None if key is None else key_fields(vars(key), fixture_names)
    return output


async def wait_for(read, label):
    deadline = time.monotonic() + 90
    while True:
        value = await read()
        if value:
            return value
        if time.monotonic() >= deadline:
            raise TimeoutError(label)
        await asyncio.sleep(2)


class KeyProbe:
    def __init__(self, args, report):
        self.endpoint = f"sandbox.{args.region}.aliyuncs.com"
        self.mode = args.direction
        self.report = report
        self.client = AgentSandbox(endpoint=self.endpoint, request_timeout=20)
        self.teams = self.resource(self.client, "Team")
        self.keys = self.resource(self.client, "ApiKey")
        marker = uuid.uuid4().hex
        self.name = "sdk-key-" + marker[:14]
        self.description = "SDK credential test " + marker
        self.team_id = None
        self.key_id = None
        self.key_names = set()
        self.delete_submitted = False
        self.stage = "Team.create"

    def resource(self, client, name):
        return getattr(client, ("Async" if self.mode == "async" else "") + name)

    def record(self, method, observation, **values):
        print(json.dumps(dict(mode=self.mode, method=method, observation=observation, **values)),
              file=self.report, flush=True)

    def record_return(self, method, result, **arguments):
        self.record(method, "SDK return", input=key_fields(arguments, self.key_names),
                    return_type=type(result).__name__, output=key_return(result, self.key_names))

    async def owned_team(self):
        rows = await items(self.teams.list(team_name=self.name, page_size=20))
        matches = [row for row in rows if row.team_name == self.name and row.description == self.description]
        if not matches:
            return None
        require(len(matches) == 1, "ambiguous test Team")
        detail = (await resolve(self.teams.get_info(matches[0].team_id))).team
        require(detail.team_name == self.name and detail.description == self.description
                and detail.team_id == matches[0].team_id, "test Team identity mismatch")
        return detail.team_id

    async def key_list(self):
        rows = await items(self.keys.list(team_id=self.team_id, page_size=100))
        require(all(row.team_id == self.team_id for row in rows), "Team filter returned another Team's key")
        return rows

    async def owned_key(self):
        rows = await self.key_list()
        if not rows:
            return None
        require(len(rows) == 1, "unexpected additional key on the exclusive Team")
        row = rows[0]
        require(self.key_id and row.api_key_id == self.key_id and row.api_key_name in self.key_names,
                "key list did not match the actual creation receipt")
        try:
            key = (await resolve(self.keys.get_info(row.api_key_id))).api_key
        except CloudApiError as error:
            if error.status_code == 404 and error.code == "ApiKeyNotFound":
                return None
            raise
        require(key.api_key_id == row.api_key_id and key.team_id == self.team_id
                and key.api_key_name in self.key_names, "independent key identity mismatch")
        return key

    def plaintext(self, key, expected_id):
        require(key.api_key_id == expected_id and key.team_id == self.team_id, "credential identity mismatch")
        value = key.api_key_value
        require(isinstance(value, str) and len(value) > 4 and value.startswith("e2b_")
                and "*" not in value and value != key.api_key_mask, "usable credential missing from response")
        return value

    async def sandbox_read(self, client, *, show_page=False):
        page = self.resource(client, "Sandbox").list(team_id=self.team_id, max_results=1)
        rows = await resolve(page.next_items())
        require(rows == [] and page.last_metadata.status_code == 200, "expected an empty page on the new Team")
        if show_page:
            self.record("Sandbox.list", "page with create_api_key_if_missing=True",
                        input={"team_id": "<team-id>", "max_results": 1}, return_type=type(page).__name__,
                        page_type=type(page.last_result).__name__, output=rows,
                        http=page.last_metadata.status_code)
        return 200

    async def check_access(self, value, allowed):
        client = AgentSandbox(endpoint=self.endpoint, api_key=value, api_key_team_id=self.team_id,
                              request_timeout=20)

        async def observed():
            try:
                status = await self.sandbox_read(client)
            except CloudApiError as error:
                if error.status_code not in (401, 403):
                    raise
                status = error.status_code
            return status if (status == 200) == allowed else None

        return await wait_for(observed, "Team key access did not converge")

    async def key_gone(self):
        try:
            await resolve(self.keys.get_info(self.key_id))
        except CloudApiError as error:
            if error.status_code == 404 and error.code == "ApiKeyNotFound":
                return not await self.key_list()
            raise
        return False

    async def delete_key(self):
        await wait_for(self.owned_key, "key receipt, list and detail did not agree")
        self.stage = "ApiKey.delete"
        self.delete_submitted = True
        result = await resolve(self.keys.delete(self.key_id))
        self.record_return("ApiKey.delete", result, api_key_id=self.key_id)
        await wait_for(self.key_gone, "key deletion was not confirmed by detail and list")
        self.record("ApiKey.delete", "detail 404 ApiKeyNotFound and empty Team key list",
                    http=result.api_metadata.status_code)
        self.key_id = None
        self.key_names.clear()
        self.delete_submitted = False

    async def explicit_key(self):
        name = self.name + "-key"
        self.stage = "ApiKey.create"
        self.key_names = {name}
        try:
            result = await resolve(self.keys.create(team_id=self.team_id, api_key_name=name))
        except CloudApiError as error:
            if error.status_code in (400, 401, 403, 404, 409, 422):
                self.key_names.clear()
            raise
        receipt = result.api_key
        require(receipt.team_id == self.team_id and receipt.api_key_name == name
                and isinstance(receipt.api_key_id, str) and receipt.api_key_id, "invalid create receipt")
        self.key_id = receipt.api_key_id
        self.record_return("ApiKey.create", result, team_id=self.team_id, api_key_name=name)
        await wait_for(self.owned_key, "created key did not match the receipt in list and detail")
        first = self.plaintext(result.api_key, self.key_id)
        first_http = await self.check_access(first, True)
        self.record("ApiKey.create", "matched independent POP identity and authenticated Sandbox query",
                    http=result.api_metadata.status_code, sandbox_http=first_http)

        renamed = name + "-updated"
        self.stage = "ApiKey.update"
        self.key_names.add(renamed)
        update = await resolve(self.keys.update(self.key_id, api_key_name=renamed))
        self.record_return("ApiKey.update", update, api_key_id=self.key_id, api_key_name=renamed)

        async def renamed_key():
            detail = await self.owned_key()
            return detail and detail.api_key_name == renamed

        await wait_for(renamed_key, "key rename was not visible")
        self.record("ApiKey.update", "independent detail returned updated name on same ID",
                    http=update.api_metadata.status_code)
        self.stage = "ApiKey.reset"
        reset = await resolve(self.keys.reset(self.key_id))
        self.record_return("ApiKey.reset", reset, api_key_id=self.key_id)
        rotated = self.plaintext(reset.api_key, self.key_id)
        require(not hmac.compare_digest(first, rotated), "rotation returned the previous credential")
        new_http = await self.check_access(rotated, True)
        old_http = await self.check_access(first, False)
        self.record("ApiKey.reset", "same ID, changed value; new credential worked and old one was rejected",
                    http=reset.api_metadata.status_code, new_sandbox_http=new_http, old_sandbox_http=old_http)
        await self.delete_key()
        revoked_http = await self.check_access(rotated, False)
        self.record("ApiKey.delete", "previously working rotated credential rejected", sandbox_http=revoked_http)

    async def automatic_key(self):
        require(not await self.key_list(), "automatic creation requires an empty Team")
        self.stage = "Sandbox.list (automatic key)"
        self.key_names = {AUTO_KEY_NAME}
        client = AgentSandbox(endpoint=self.endpoint, create_api_key_if_missing=True, request_timeout=20)
        try:
            await self.sandbox_read(client, show_page=True)
        finally:
            # This pinned preview only stores this ID after its own POP CreateApiKey
            # succeeds. A concurrent caller's reusable key does not enter this map.
            # The successful public Sandbox query is the separate business assertion.
            issued = client._current_sandboxes._keys._created_keys.get(self.team_id)
            if issued is not None:
                self.key_id = issued[0]
        require(self.key_id, "automatic creation returned no independently attributable receipt")
        await wait_for(self.owned_key, "automatic key did not match its create receipt in list and detail")
        await self.sandbox_read(client)
        again = await self.owned_key()
        require(again is not None and again.api_key_id == self.key_id, "repeat query changed the selected key")
        self.record("Sandbox.list", "opt-in creation from empty Team; two authenticated reads with one Team key",
                    sandbox_http=200)
        await self.delete_key()

    async def finish(self):
        if self.key_names:
            # A name and an empty page cannot establish ownership after an uncertain POST.
            require(self.key_id, "creation receipt unavailable; retain the fixture for reconciliation")
            if self.delete_submitted:
                await wait_for(self.key_gone, "prior key delete remains unconfirmed; retain the fixture")
                self.record("ApiKey.delete", "independent checks confirmed absence after incomplete delete")
            else:
                # A 404 and an empty list immediately after create can reflect propagation.
                # Wait for the issued ID to appear before deleting it or its Team.
                await self.delete_key()
        require(not await self.key_list(), "remaining keys require reconciliation before deleting Team")
        require(await self.owned_team() == self.team_id, "Team ownership changed before deletion")
        self.stage = "Team.delete"
        async def gone():
            try:
                await resolve(self.teams.get_info(self.team_id))
            except CloudApiError as error:
                if error.status_code == 404 and error.code in ("TeamNotFound", "ResourceNotFound.Team"):
                    return not await items(self.teams.list(team_name=self.name, page_size=20))
                raise
            return False

        try:
            result = await resolve(self.teams.delete(self.team_id))
        except Exception:
            await wait_for(gone, "Team delete outcome unknown; reconcile the named fixture")
            self.record("Team.delete", "detail and list confirmed absence without a delete acknowledgement")
            raise
        await wait_for(gone, "Team deletion was not independently confirmed")
        self.record("Team.delete", "Team detail 404 and exact-name list empty", http=result.api_metadata.status_code)

    async def run(self):
        require(not await items(self.teams.list(team_name=self.name, page_size=20)), "test Team name in use")
        # The generated fixture name lets the operator reconcile an interrupted run.
        self.record("Team.create", "unique test fixture", fixture_name=self.name)
        submitted = True
        receipt_id = None
        try:
            try:
                result = await resolve(self.teams.create(team_name=self.name, description=self.description))
            except CloudApiError as error:
                if error.status_code in (400, 401, 403, 404, 409, 422):
                    submitted = False
                raise
            receipt_id = result.team.team_id
            if not isinstance(receipt_id, str) or not receipt_id:
                submitted = False
                raise RuntimeError("invalid Team creation receipt; retain fixture")
            self.team_id = await wait_for(self.owned_team, "created Team was not independently visible")
            if self.team_id != receipt_id:
                submitted = False
                raise RuntimeError("Team create receipt conflicts with the independently located Team")
            require(not await self.key_list(), "could not confirm an empty newly created Team")
            await self.explicit_key()
            await self.automatic_key()
        except Exception as error:
            self.record(self.stage, "operation or business assertion failed", error=type(error).__name__)
            raise
        finally:
            if submitted:
                if not self.team_id:
                    self.team_id = await wait_for(self.owned_team, "could not reconcile the Team create")
                require(receipt_id is None or self.team_id == receipt_id, "Team identity conflict during cleanup")
                await self.finish()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--region", required=True, help="Alibaba Cloud region, for example cn-hangzhou")
    parser.add_argument("--direction", choices=("sync", "async"), required=True)
    parser.add_argument("--report", type=Path, required=True, help="new path for sanitized results")
    parser.add_argument("--confirm-long-lived-key-changes", action="store_true",
                        help="explicitly allow creation, rotation and deletion of test-only Team keys")
    args = parser.parse_args()
    if not args.confirm_long_lived_key_changes:
        parser.error("live credential changes require --confirm-long-lived-key-changes")
    if not re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)+", args.region):
        parser.error("provide a regional identifier")
    if __version__ != "0.0.1rc0":
        parser.error("install the 0.0.1-preview (0.0.1rc0) wheel")
    with args.report.open("x", encoding="utf-8") as report:
        probe = KeyProbe(args, report)
        try:
            asyncio.run(probe.run())
        except Exception as error:
            # POP exceptions can contain key material. Keep only the error class/status.
            info = {"error": type(error).__name__}
            if isinstance(error, CloudApiError) and error.status_code is not UNSET:
                info["http"] = error.status_code
            probe.record("test", "incomplete; reconcile the named fixture if cleanup was not confirmed", **info)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
