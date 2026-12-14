"""Test long-lived preview Team keys on a newly created, exclusively owned Team."""

import argparse
import asyncio
from contextlib import asynccontextmanager, contextmanager
import hmac
import inspect
import io
import json
import os
import re
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from agent_sandbox_sdk import UNSET, AgentSandbox, CloudApiError, __version__
from darabonba.exceptions import ResponseException


AUTO_KEY_NAME = "agent-sandbox-sdk-preview"
PUBLIC_ERROR_CODES = {
    "AccessDenied", "Forbidden", "Forbidden.RAM", "NoPermission", "SignatureDoesNotMatch",
    "InvalidAccessKeyId.NotFound", "InvalidAccessKeyId", "InvalidSecurityToken.Expired",
    "InvalidTimeStamp.Expired", "Throttling", "ApiKeyNotFound", "SandboxNotFound",
    "TeamNotFound", "ResourceNotFound.Team", "TemplateNotFound", "InvalidApiKeyStatus", "Conflict.TeamHasTemplates",
}


def error_fields(error):
    result = {"error": type(error).__name__}
    if isinstance(error, (CloudApiError, ResponseException)):
        if isinstance(error.status_code, int):
            result["http"] = error.status_code
        if isinstance(error.code, str):
            result["code"] = error.code if error.code in PUBLIC_ERROR_CODES else "<unlisted>"
    return result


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
        ("name", fixture_names, "<key-name>"),
        ("status", ("active", "inactive", "disabled", "expired"), "<status>"),
        ("api_key_value", (), "<redacted>"),
    ])


def key_return(result, fixture_names):
    """Project one returned SDK model. Free text and transport headers may contain credentials."""
    body = result if isinstance(result, dict) else vars(result)
    output = public_fields(body, [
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
        self.workload = getattr(args, "workload", "keys")
        self.gen2_image = getattr(args, "gen2_image", None)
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
        self.stage = "Team.list (read-only preflight)"
        self.failed_stage = None
        self.sandbox_pending = False
        self.confirmed_sandbox_id = None
        self.template_baseline = None
        self.gen2_template_pending = False
        self.removed_gen2_template = False

    def prepare_template_admin(self):
        # Only the optional generation-one base fixture needs a native
        # inventory; the preview public Template API lists generation two.
        from alibabacloud_credentials.client import Client as Credentials
        from alibabacloud_sandbox20260820 import models
        from alibabacloud_sandbox20260820.client import Client
        from alibabacloud_tea_openapi.models import Config

        self.native = Client(Config(credential=Credentials(), endpoint=self.endpoint,
                                    connect_timeout=5000, read_timeout=20000))
        self.native_models = models

    async def native_templates(self):
        templates = {}
        token, seen = None, set()
        while True:
            request = self.native_models.ListTemplatesRequest(team_id=self.team_id, max_results=100, next_token=token)
            response = await resolve(self.native_operation("list_templates")(request))
            require(response.status_code == 200 and response.body.code == "200", "template list not confirmed")
            require(isinstance(response.body.templates, list), "template list omitted its entries")
            for row in response.body.templates:
                require(row.team_id == self.team_id and row.team_name in (None, self.name) and row.template_id
                        and row.template_id not in templates, "template list contains unverified ownership or IDs")
                templates[row.template_id] = row
            token = response.body.next_token
            if not token:
                return templates
            require(token not in seen, "template list cursor repeated")
            seen.add(token)

    def native_operation(self, method):
        return getattr(self.native, method + ("_async" if self.mode == "async" else ""))

    async def remove_generated_base(self):
        current = await self.native_templates()
        require(self.template_baseline <= current.keys(), "template baseline changed on the exclusive Team")
        new_ids = current.keys() - self.template_baseline
        if not new_ids:
            return False
        require(self.confirmed_sandbox_id, "new template without a positively identified test instance; retain it")
        require(len(new_ids) == 1, "more than one new template on the exclusive Team")
        template_id, = new_ids
        row = current[template_id]
        require(row.name == "base" and template_id != "base", "unrecognized template side effect")
        get = self.native_operation("get_template")
        query = self.native_models.GetTemplateRequest(team_id=self.team_id)
        detail = await resolve(get(template_id, query))
        item = detail.body
        require(detail.status_code == 200 and item.code == "200" and item.template_id == template_id
                and item.name == row.name and item.team_id == row.team_id == self.team_id
                and item.team_name == self.name and row.team_name in (None, self.name)
                and item.created_time == row.created_time, "template identity differed between list and detail")
        created = datetime.fromisoformat(item.created_time.replace("Z", "+00:00"))
        # Compare at the precision supplied by POP. A timestamp without fractions
        # identifies a whole second; the service can also return microseconds.
        lower = self.template_started
        if "." not in item.created_time:
            lower = lower.replace(microsecond=0)
        require(created.tzinfo is not None and lower <= created
                <= self.template_ended, "template creation time outside this sandbox operation")
        require(await self.owned_team() == self.team_id, "Team identity changed before template cleanup")

        async def gone():
            try:
                await resolve(get(template_id, query))
            except ResponseException as error:
                if error.status_code == 404 and error.code in ("TemplateNotFound", "ResourceNotFound.Template"):
                    return template_id not in await self.native_templates()
                raise
            return False

        self.record("POP template cleanup", "new base verified by two matching Team-scoped identities",
                    created_utc=created.isoformat())
        try:
            response = await resolve(self.native_operation("delete_template")(
                template_id, self.native_models.DeleteTemplateRequest(team_id=self.team_id)))
            require(response.status_code == 200 and response.body.code == "200", "template deletion not acknowledged")
            self.record("POP template cleanup", "delete acknowledgement", http=response.status_code)
        except Exception as error:
            self.record("POP template cleanup", "delete call raised; reconciling the same ID", **error_fields(error))
        await wait_for(gone, "template deletion not confirmed by detail and list; retain Team")
        self.record("POP template cleanup", "detail 404 and owned ID absent from Team list", detail_http=404)
        return True

    def resource(self, client, name):
        return getattr(client, ("Async" if self.mode == "async" else "") + name)

    def record(self, method, observation, **values):
        now = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
        print(json.dumps(dict(utc=now, mode=self.mode, method=method, observation=observation, **values)),
              file=self.report, flush=True)

    def record_return(self, method, result, **arguments):
        output = key_return(result, self.key_names)
        sample = {"http": result.api_metadata.status_code}
        if method in ("ApiKey.create", "ApiKey.reset") and output.get("api_key") is not None:
            key = result.api_key
            if method == "ApiKey.create":
                sample.update(name=output["api_key"].get("name", UNSET),
                              status=output["api_key"].get("status", UNSET))
            else:
                sample["same_key_id"] = key.api_key_id == arguments["api_key_id"]
            value = key.api_key_value
            sample["has_value"] = isinstance(value, str) and bool(value) and "*" not in value
        else:
            # These come from the actual response; retain omission and redact arbitrary free text.
            sample.update(code=output.get("code", UNSET), message=output.get("message", UNSET))
        printed = io.StringIO()
        print(type(result).__name__, sample, file=printed)
        self.record(method, "SDK return", input=key_fields(arguments, self.key_names),
                    return_type=type(result).__name__, output=output, sample_stdout=printed.getvalue().rstrip("\n"))

    async def owned_team(self):
        rows = await items(self.teams.list(name=self.name, max_results=20))
        matches = [row for row in rows if row.name == self.name and row.description == self.description]
        if not matches:
            return None
        require(len(matches) == 1, "ambiguous test Team")
        detail = (await resolve(self.teams.get_info(matches[0].team_id))).team
        require(detail.name == self.name and detail.description == self.description
                and detail.team_id == matches[0].team_id, "test Team identity mismatch")
        return detail.team_id

    async def key_list(self):
        rows = await items(self.keys.list(team_id=self.team_id, max_results=100))
        require(all(row.team_id == self.team_id for row in rows), "Team filter returned another Team's key")
        return rows

    async def owned_key(self):
        rows = await self.key_list()
        if not rows:
            return None
        require(len(rows) == 1, "unexpected additional key on the exclusive Team")
        row = rows[0]
        require(self.key_id and row.api_key_id == self.key_id and row.name in self.key_names,
                "key list did not match the actual creation receipt")
        try:
            key = (await resolve(self.keys.get_info(row.api_key_id, team_id=self.team_id))).api_key
        except CloudApiError as error:
            if error.status_code == 404 and error.code == "ApiKeyNotFound":
                return None
            raise
        require(key.api_key_id == row.api_key_id and key.team_id == self.team_id
                and key.name in self.key_names, "independent key identity mismatch")
        return key

    def plaintext(self, key, expected_id):
        require(key.api_key_id == expected_id and key.team_id == self.team_id, "credential identity mismatch")
        value = key.api_key_value
        require(isinstance(value, str) and value and value.isascii() and value.isprintable() and " " not in value
                and "*" not in value and value != key.api_key_mask, "usable credential missing from response")
        return value

    async def sandbox_read(self, client, *, show_page=False, expect_empty=True):
        page = self.resource(client, "Sandbox").list(team_id=self.team_id, max_results=1)
        rows = await resolve(page.next_items())
        status = page.last_metadata.status_code
        require(200 <= status < 300, "Sandbox list did not return a successful page")
        if expect_empty:
            require(rows == [], "expected an empty page on the new Team")
        if show_page:
            self.record("Sandbox.list", "page with create_api_key_if_missing=True",
                        input={"team_id": "<team-id>", "max_results": 1}, return_type=type(page).__name__,
                        page_type=type(page.last_result).__name__, output=rows,
                        http=status)
        return status

    async def check_access(self, value, allowed):
        client = AgentSandbox(endpoint=self.endpoint, api_key=value, api_key_team_id=self.team_id,
                              request_timeout=20)

        async def observed():
            try:
                status = await self.sandbox_read(client, expect_empty=allowed)
            except CloudApiError as error:
                if error.status_code not in (401, 403):
                    raise
                status = error.status_code
            return status if (200 <= status < 300) == allowed else None

        return await wait_for(observed, "Team key access did not converge")

    async def key_gone(self):
        try:
            await resolve(self.keys.get_info(self.key_id, team_id=self.team_id))
        except CloudApiError as error:
            if error.status_code == 404 and error.code == "ApiKeyNotFound":
                return not await self.key_list()
            raise
        return False

    async def delete_key(self, previously_working_value=None):
        key = await wait_for(self.owned_key, "key receipt, list and detail did not agree")
        require(key.status in ("active", "inactive"), "unsupported Key status during cleanup")
        if key.status == "active":
            self.stage = "ApiKey.update (disable)"
            update = await resolve(self.keys.update(self.key_id, team_id=self.team_id, status="inactive"))
            self.record_return("ApiKey.update", update, api_key_id=self.key_id, team_id=self.team_id, status="inactive")

            async def inactive():
                current = await self.owned_key()
                return current is not None and current.status == "inactive"

            await wait_for(inactive, "Key did not become inactive")
            self.record(self.stage, "independent detail reported inactive for the same ID")
        if previously_working_value is not None:
            disabled = await self.check_access(previously_working_value, False)
            self.record("ApiKey.update (disable)", "previously valid credential rejected before deletion",
                        sandbox_http=disabled)
        self.stage = "ApiKey.delete"
        self.delete_submitted = True
        result = await resolve(self.keys.delete(self.key_id, team_id=self.team_id))
        self.record_return("ApiKey.delete", result, api_key_id=self.key_id, team_id=self.team_id)
        await wait_for(self.key_gone, "key deletion was not confirmed by detail and list")
        self.record("ApiKey.delete", "detail 404 ApiKeyNotFound and empty Team key list",
                    http=result.api_metadata.status_code)
        self.key_id = None
        self.key_names.clear()
        self.delete_submitted = False
        if previously_working_value is not None:
            revoked = await self.check_access(previously_working_value, False)
            self.record("ApiKey.delete", "disabled credential still rejected after deletion", sandbox_http=revoked)

    @contextmanager
    def creating_key(self, name):
        require(not self.key_names, "unexpected repeated issuance")
        self.key_names.add(name)
        try:
            yield
        except CloudApiError as error:
            if error.status_code in (400, 401, 403, 404, 409, 422):
                self.key_names.clear()
            raise

    def identify_key(self, key):
        require(key.team_id == self.team_id and (key.name is UNSET or key.name in self.key_names)
                and isinstance(key.api_key_id, str) and key.api_key_id, "invalid create receipt")
        self.key_id = key.api_key_id

    async def explicit_key(self):
        name = self.name + "-key"
        self.stage = "ApiKey.create"
        with self.creating_key(name):
            result = await resolve(self.keys.create(team_id=self.team_id, name=name))
        self.identify_key(result.api_key)
        self.record_return("ApiKey.create", result, team_id=self.team_id, name=name)
        await wait_for(self.owned_key, "created key did not match the receipt in list and detail")
        first = self.plaintext(result.api_key, self.key_id)
        first_http = await self.check_access(first, True)
        self.record("ApiKey.create", "matched independent POP identity and authenticated Sandbox query",
                    http=result.api_metadata.status_code, sandbox_http=first_http)

        renamed = name + "-updated"
        self.stage = "ApiKey.update"
        self.key_names.add(renamed)
        update = await resolve(self.keys.update(self.key_id, team_id=self.team_id, name=renamed))
        self.record_return("ApiKey.update", update, api_key_id=self.key_id, team_id=self.team_id, name=renamed)

        async def renamed_key():
            detail = await self.owned_key()
            return detail and detail.name == renamed

        await wait_for(renamed_key, "key rename was not visible")
        self.record("ApiKey.update", "independent detail returned updated name on same ID",
                    http=update.api_metadata.status_code)
        self.stage = "ApiKey.reset"
        reset = await resolve(self.keys.reset(self.key_id, team_id=self.team_id))
        self.record_return("ApiKey.reset", reset, api_key_id=self.key_id, team_id=self.team_id)
        rotated = self.plaintext(reset.api_key, self.key_id)
        require(not hmac.compare_digest(first, rotated), "rotation returned the previous credential")
        new_http = await self.check_access(rotated, True)
        old_http = await self.check_access(first, False)
        self.record("ApiKey.reset", "same ID, changed value; new credential worked and old one was rejected",
                    http=reset.api_metadata.status_code, new_sandbox_http=new_http, old_sandbox_http=old_http)
        await self.delete_key(rotated)

    @asynccontextmanager
    async def gen2_template(self):
        api = self.resource(self.client, "Template")
        name = self.name + "-gen2"
        tags = [{"tag_key": "sdk-key-test", "tag_value": self.name}]

        async def lookup():
            rows = await items(api.list(team_id=self.team_id, resource_tags=tags))
            if not rows:
                return None
            require(len(rows) == 1, "ambiguous template tag in test Team")
            row = rows[0]
            require(row.name == name and row.team_id == self.team_id and row.template_type in (UNSET, "default")
                    and isinstance(row.template_id, str) and row.template_id, "invalid template identity")
            return row

        require(await lookup() is None, "test template tag already in use")
        submitted = True
        self.gen2_template_pending = True
        receipt_id = None
        try:
            try:
                created = await resolve(api.create(name, team_id=self.team_id, resource_tags=tags,
                    build_config={"image": self.gen2_image, "os_type": "linux-amd64"},
                    runtime_config={"memory_size": 2048}))
            except CloudApiError as error:
                if error.status_code in {400, 401, 403, 404, 409, 422}:
                    submitted = False
                    self.gen2_template_pending = False
                raise
            receipt_id = created.template.template_id
            require(isinstance(receipt_id, str) and receipt_id, "missing template ID in create receipt")

            async def ready():
                row = await lookup()
                if row is None:
                    return False
                require(row.template_id == receipt_id and row.status.state != "error",
                        "template identity changed or build failed")
                return row.status.state == "ready"

            await wait_for(ready, "generation-two template did not become ready")
            self.record("Template.create", "ready generation-two test template", http=created.api_metadata.status_code)
            yield receipt_id
        finally:
            if submitted:
                require(not self.sandbox_pending, "sandbox cleanup unresolved; retain owned template")
                row = await lookup()
                if row is None and not receipt_id:
                    row = await wait_for(lookup, "missing template receipt and matching tag; retain Team")
                candidate = row.template_id if row is not None else receipt_id
                detail = (await resolve(api.get_info(candidate, team_id=self.team_id))).template
                require(detail.team_id == self.team_id and detail.template_id == candidate
                        and detail.name == name and detail.template_type in (UNSET, "default")
                        and isinstance(detail.resource_tags, list)
                        and any(t.tag_key == "sdk-key-test" and t.tag_value == self.name for t in detail.resource_tags),
                        "template ownership unconfirmed before delete")
                deleted = await resolve(api.delete(candidate, team_id=self.team_id))

                async def gone():
                    try:
                        await resolve(api.get_info(candidate, team_id=self.team_id))
                    except CloudApiError as error:
                        if error.status_code == 404 and error.code == "TemplateNotFound":
                            return await lookup() is None
                        raise
                    return False

                await wait_for(gone, "test template deletion unconfirmed")
                self.gen2_template_pending = False
                self.removed_gen2_template = True
                self.record("Template.delete", "detail 404 and tagged list empty", http=deleted.api_metadata.status_code)
                require(receipt_id is None or receipt_id == candidate, "conflicting template identity")

    async def sandbox_workload(self, client, key_value, template_id="base"):
        control = self.resource(client, "Sandbox")
        independent = self.resource(AgentSandbox(endpoint=self.endpoint, api_key=key_value,
                                    api_key_team_id=self.team_id, request_timeout=20), "Sandbox")
        marker = {"sdkKeyProbe": self.name}
        sid = None
        identity_observed = False

        def matches(info):
            return isinstance(info.metadata, dict) and info.metadata.get("sdkKeyProbe") == self.name

        async def detail(sandbox_id):
            try:
                return await resolve(independent.get_info(sandbox_id, team_id=self.team_id))
            except CloudApiError as error:
                if error.status_code == 404 and error.code in (UNSET, None, "", 404, "404", "SandboxNotFound"):
                    return None
                raise

        async def locate():
            # Prefer the receipt. An uncertain POST may have produced no handle or ID.
            if sid:
                row = await detail(sid)
                if row is not None:
                    require(matches(row) and row.sandbox_id == sid, "receipt and sandbox identity disagree")
                    self.confirmed_sandbox_id = sid
                    return sid, True
                if identity_observed:
                    return sid, False
            states = ["running", "paused", "snapshotting", "snapshot_failed", "terminated"]
            rows = await items(independent.list(team_id=self.team_id, state=states, max_results=100))
            candidates = [row for row in rows if matches(row)]
            if not candidates:
                return None
            require(len(candidates) == 1, "ambiguous sandbox metadata in disposable Team")
            candidate = candidates[0]
            require(not sid or candidate.sandbox_id == sid, "sandbox list disagrees with creation receipt")
            current = await detail(candidate.sandbox_id)
            if current is None:
                return (candidate.sandbox_id, False) if candidate.state == "terminated" else None
            require(current.sandbox_id == candidate.sandbox_id and matches(current), "sandbox identity mismatch")
            self.confirmed_sandbox_id = candidate.sandbox_id
            return candidate.sandbox_id, True

        if template_id == "base":
            self.stage = "POP template baseline"
            self.template_baseline = set(await self.native_templates())
            self.record(self.stage, "captured before sandbox creation", count=len(self.template_baseline))
        self.template_started = datetime.now(timezone.utc)
        self.sandbox_pending = True
        self.stage = "Sandbox.create (automatic key)"
        self.record(self.stage, "submitting one private instance", fixture_name=self.name, timeout=180,
                    template="base" if template_id == "base" else "owned-gen2")
        try:
            try:
                sb = await resolve(control.create(template_id=template_id, team_id=self.team_id, timeout=180,
                                                  metadata=marker, network={"allow_public_traffic": False}))
            except CloudApiError as error:
                if error.status_code in (400, 401, 403, 404, 409, 422):
                    self.sandbox_pending = False
                sid = getattr(error, "sandbox_id", None)
                raise
            sid = sb.sandbox_id
            confirmed_id, active = await wait_for(locate, "owned sandbox was not visible")
            require(active and confirmed_id == sid, "new sandbox could not be independently identified")
            identity_observed = True
            self.stage = "Sandbox.files (automatic key)"
            data = b"preview-Team-key\x00\xff\n" + uuid.uuid4().bytes
            path = "/tmp/preview-team-key-roundtrip.bin"
            written = await resolve(sb.files.write(path, data, request_timeout=20))
            readback = await resolve(sb.files.read(path, format="bytes", request_timeout=20))
            require(written.path == path and readback == data, "envd file round trip did not match")
            self.record(self.stage, "wrote and read back the exact binary payload", write_type=type(written).__name__,
                        read_type=type(readback).__name__, byte_count=len(readback))
        finally:
            self.template_ended = datetime.now(timezone.utc)
            if self.sandbox_pending:
                prior_stage = self.stage
                self.stage = "Sandbox.kill (automatic key)"
                owned_id, active = await wait_for(locate, "sandbox outcome unknown; retain Team and Key")
                if active:
                    async def gone():
                        return await detail(owned_id) is None

                    try:
                        removed = await resolve(control.kill(owned_id, team_id=self.team_id))
                        require(200 <= removed.api_metadata.status_code < 300,
                                "Sandbox kill did not return a success response")
                    finally:
                        await wait_for(gone, "sandbox deletion was not independently confirmed")
                        self.sandbox_pending = False
                    self.record(self.stage, "delete acknowledged and independent detail returned 404",
                                http=removed.api_metadata.status_code, detail_http=404)
                else:
                    self.sandbox_pending = False
                    self.record(self.stage, "independently identified instance already returned detail 404")
                self.stage = prior_stage

    async def automatic_key(self):
        require(not await self.key_list(), "automatic creation requires an empty Team")
        self.stage = "Sandbox.list (automatic key)"
        client = AgentSandbox(endpoint=self.endpoint, create_api_key_if_missing=True, request_timeout=20)
        # Observe the actual CreateApiKey response on this client's bound resource.
        # A Key found by a later list alone might belong to another caller.
        api = self.resource(client, "ApiKey")
        create = api.create
        issued = None

        def capture(result):
            nonlocal issued
            self.identify_key(result.api_key)
            issued = self.plaintext(result.api_key, self.key_id)
            return result

        def observe(**kwargs):
            with self.creating_key(AUTO_KEY_NAME):
                return capture(create(**kwargs))

        async def observe_async(**kwargs):
            with self.creating_key(AUTO_KEY_NAME):
                return capture(await create(**kwargs))

        api.create = staticmethod(observe_async if self.mode == "async" else observe)
        await self.sandbox_read(client, show_page=True)
        require(issued, "automatic creation returned no independently attributable receipt")
        await wait_for(self.owned_key, "automatic key did not match its create receipt in list and detail")
        repeated_status = await self.sandbox_read(client)
        again = await self.owned_key()
        require(again is not None and again.api_key_id == self.key_id, "repeat query changed the selected key")
        self.record("Sandbox.list", "opt-in creation from empty Team; two authenticated reads with one Team key",
                    sandbox_http=repeated_status)
        if self.workload != "keys":
            if self.workload == "gen2":
                async with self.gen2_template() as template_id:
                    await self.sandbox_workload(client, issued, template_id)
            else:
                await self.sandbox_workload(client, issued)
            again = await self.owned_key()
            require(again is not None and again.api_key_id == self.key_id, "Sandbox workload changed the Team Key")
            self.record("ApiKey.list", "same single issued Key after the Sandbox workload")
        await self.delete_key(issued)

    async def finish(self):
        require(not self.sandbox_pending, "sandbox cleanup unconfirmed; retain Team and Key for reconciliation")
        require(not self.gen2_template_pending, "template cleanup unconfirmed; retain Team and Key for reconciliation")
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
        removed_base = False
        if self.template_baseline is not None:
            self.stage = "POP template cleanup"
            removed_base = await self.remove_generated_base()
            require(not await self.native_templates(), "other templates remain on Team; retain fixture")
        await self.delete_team(removed_base or self.removed_gen2_template)

    async def delete_team(self, removed_template):
        self.stage = "Team.delete"
        async def gone():
            try:
                await resolve(self.teams.get_info(self.team_id))
            except CloudApiError as error:
                if error.status_code == 404 and error.code in ("TeamNotFound", "ResourceNotFound.Team"):
                    return not await items(self.teams.list(name=self.name, max_results=20))
                raise
            return False

        # A confirmed removal can precede the Team service's template count.
        # Only its explicit dependency rejection permits resubmitting this DELETE.
        for delay in (0, 2, 5, 10, 20, 40):
            if delay:
                await asyncio.sleep(delay)
                if await gone():
                    self.record(self.stage, "detail 404 and exact-name list empty before retry")
                    return
                require(await self.owned_team() == self.team_id and not await self.key_list(),
                        "Team identity or inventory changed; do not retry")
                existing_templates = (await items(self.resource(self.client, "Template").list(team_id=self.team_id))
                                      if self.removed_gen2_template else await self.native_templates())
                require(not existing_templates, "Team inventory changed; do not retry")
            try:
                result = await resolve(self.teams.delete(self.team_id))
            except Exception as error:
                self.record(self.stage, "delete call raised", **error_fields(error))
                if (removed_template and isinstance(error, CloudApiError) and error.status_code == 409
                        and error.code == "Conflict.TeamHasTemplates"):
                    if delay == 40:
                        raise
                    continue
                await wait_for(gone, "Team delete outcome unknown; reconcile the named fixture")
                self.record(self.stage, "detail and list confirmed absence without a delete acknowledgement")
                raise
            self.record(self.stage, "delete acknowledgement", http=result.api_metadata.status_code)
            await wait_for(gone, "Team deletion was not independently confirmed")
            self.record(self.stage, "Team detail 404 and exact-name list empty", http=result.api_metadata.status_code)
            return

    async def run(self):
        started = time.monotonic()
        self.record(self.stage, "started")
        try:
            pages = self.teams.list(name=self.name, max_results=20)
            require(not await items(pages), "test Team name in use")
            self.record(self.stage, "empty fixture-name query", http=pages.last_metadata.status_code,
                        elapsed_seconds=round(time.monotonic() - started, 3))
        except Exception as error:
            self.record(self.stage, "preflight failed before any write",
                        elapsed_seconds=round(time.monotonic() - started, 3), **error_fields(error))
            raise
        # The generated fixture name lets the operator reconcile an interrupted run.
        self.stage = "Team.create"
        self.record("Team.create", "unique test fixture", fixture_name=self.name)
        submitted = True
        receipt_id = None
        try:
            try:
                result = await resolve(self.teams.create(name=self.name, description=self.description))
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
            self.failed_stage = self.stage
            self.record(self.stage, "operation or business assertion failed", **error_fields(error))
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
    parser.add_argument("--workload", choices=("keys", "gen2", "base"), default="keys",
                        help="keys tests key CRUD and two authenticated lists; gen2 or base also creates an instance")
    parser.add_argument("--confirm-long-lived-key-changes", action="store_true",
                        help="explicitly allow creation, rotation and deletion of test-only Team keys")
    args = parser.parse_args()
    if not args.confirm_long_lived_key_changes:
        parser.error("live credential changes require --confirm-long-lived-key-changes")
    if not re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)+", args.region):
        parser.error("provide a regional identifier")
    if __version__ != "0.0.1rc0":
        parser.error("install the 0.0.1-preview (0.0.1rc0) wheel")
    args.gen2_image = os.getenv("SDK_ACCEPTANCE_TEMPLATE_IMAGE")
    if args.workload == "gen2" and not args.gen2_image:
        parser.error("supply SDK_ACCEPTANCE_TEMPLATE_IMAGE for the owned generation-two template")
    with args.report.open("x", encoding="utf-8") as report:
        probe = KeyProbe(args, report)
        started = time.monotonic()
        probe.record("test", "started", region=args.region, version=__version__)
        try:
            if args.workload == "base":
                probe.stage = "local template cleanup SDK import"
                probe.prepare_template_admin()
            probe.stage = "Team.list (read-only preflight)"
            asyncio.run(probe.run())
        except Exception as error:
            probe.record("test", "incomplete", stage=probe.failed_stage or probe.stage, last_stage=probe.stage,
                         elapsed_seconds=round(time.monotonic() - started, 3), **error_fields(error))
            return 1
        probe.record("test", "complete", elapsed_seconds=round(time.monotonic() - started, 3))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
