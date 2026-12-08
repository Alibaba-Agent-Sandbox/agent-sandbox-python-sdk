"""Run profile operations against the Sandbox API and optional legacy store."""

from __future__ import annotations

import asyncio
from dataclasses import replace
from email.utils import parsedate_to_datetime
import time
import errno
import socket
import ssl

import httpx

from . import _models as models
from . import _preview_templates as native_template
from ._common import UNSET
from ._control import CloudApiError, CloudResponseContractError, validate_native_request
from ._model_base import ApiMetadata
from ._profile_registry import ProfileRegistry
from ._template_sizes import looks_managed, physical_names, profile_sizes, select_template
from ._transport import PreviewUnsupportedError, _client_timeout


class TemplateOperationIncomplete(Exception):
    """Some writes may already have been applied. Inspect the operation before retrying."""

    def __init__(self, family, *, sandbox_id=None, template_id=None, unrecorded_index=None):
        self.operation_id = family["operation_id"]
        self.client_token = family["token"]
        members = [_profile(member) for member in family["members"]]
        if unrecorded_index is not None:
            member = members[unrecorded_index]
            members[unrecorded_index] = replace(member, operation_state="unknown",
                                                 template_id=template_id or member.template_id)
        self.members = tuple(members)
        self.sandbox_id = sandbox_id
        self.template_id = template_id
        message = f"template operation {self.operation_id}" if self.operation_id else "multi-size template operation"
        super().__init__(f"{message} is incomplete")


def _profile(member, status=UNSET):
    return models.TemplateProfileInfo(
        cpu=member["cpu"], memory_size=member["memory_size"],
        template_id=member["template_id"] or UNSET, status=status,
        operation_state=member["operation_state"],
        error=models.TemplateProfileErrorInfo(**member["error"]) if member.get("error") else UNSET,
    )


def _envelope(result):
    meta = result.api_metadata
    receipt = {"http_status": str(meta.status_code)}
    for name in ("code", "message", "request_id"):
        value = getattr(result, name, None)
        if isinstance(value, str):
            receipt[name] = value
    return receipt


def _recorded_result(family):
    receipt = family["members"][0].get("receipt") or {}
    if "http_status" not in receipt:
        raise TemplateOperationIncomplete(family)
    metadata = ApiMetadata(status_code=int(receipt["http_status"]), headers={},
                           request_id=receipt.get("request_id", UNSET))
    fields = {key: value for key, value in receipt.items() if key in ("code", "message", "request_id")}
    if family["operation"] in ("delete", "cancel"):
        return models.OperationSuccessResult(api_metadata=metadata, **fields)
    model = models.TemplateCreateResult if family["operation"] == "create" else models.TemplateUpdateResult
    return model(api_metadata=metadata, template=models.TemplateInfo(
        template_id=family["default_id"], name=family["name"], api_metadata=metadata), **fields)


def _failure(exc):
    if isinstance(exc, CloudApiError):
        return {key: value for key in ("code", "request_id") if isinstance(value := getattr(exc, key), str)}
    return {}


def _was_rejected(exc):
    # A contract or transport error after submission cannot establish what happened.
    return (isinstance(exc, CloudApiError) and not isinstance(exc, CloudResponseContractError)
            and exc.status_code in {400, 401, 403, 404, 409, 413, 422, 429})


def _transient_read_error(exc):
    if isinstance(exc, CloudApiError):
        return not isinstance(exc, CloudResponseContractError) and exc.status_code in (429, 502, 503, 504)
    if isinstance(exc, httpx.TimeoutException):
        return True
    cause = exc
    while cause is not None:
        if isinstance(cause, ssl.SSLError):
            return False
        if isinstance(cause, socket.gaierror):
            return cause.errno == socket.EAI_AGAIN
        if isinstance(cause, OSError):
            return cause.errno in (errno.ECONNABORTED, errno.ECONNREFUSED, errno.ECONNRESET,
                                   errno.ENETUNREACH, errno.EHOSTUNREACH, errno.ETIMEDOUT, errno.EPIPE)
        cause = cause.__cause__
    return isinstance(exc, (httpx.ReadError, httpx.WriteError, httpx.CloseError))


def _run_sync(task):
    """The synchronous driver executes all IO inline, including inside an existing event loop."""
    try:
        task.send(None)
    except StopIteration as done:
        return done.value
    finally:
        task.close()
    raise RuntimeError("synchronous template operation suspended")


class _Context:
    def __init__(self, cls, team_id, request_timeout, headers, asynchronous):
        self.cls = cls
        self.client = cls._client
        self.team = team_id
        self.timeout = request_timeout
        transport_timeout = _client_timeout(request_timeout)
        self.read_timeout = transport_timeout.read if isinstance(transport_timeout, httpx.Timeout) else transport_timeout
        self.headers = headers
        self.asynchronous = asynchronous
        if self.client._profile_store is not None:
            self.registry = ProfileRegistry(self.client._profile_store, str(self.client._transport._endpoint), team_id)

    async def reg(self, method, *args, **kwargs):
        fn = getattr(self.registry, method)
        if self.asynchronous:
            return await asyncio.to_thread(fn, *args, **kwargs)
        return fn(*args, **kwargs)

    def options(self, *, template_id=None, body=UNSET, query=None):
        path = {"teamId": self.team}
        if template_id is not None:
            path["templateId"] = template_id
        return {"path": path, "query": {} if query is None else query, "body": body,
                "headers": self.headers, "request_timeout": self.timeout}

    async def native(self, action, options):
        backend = native_template if action in native_template.ACTIONS else self.client._current_sandboxes
        attempts = 3 if action in ("GetTemplate", "ListTemplates", "ListSandboxes") else 1
        deadline = time.monotonic() + self.read_timeout if self.read_timeout is not None else None
        for attempt in range(attempts):
            try:
                if self.asynchronous:
                    return await backend.call_async(self.cls, action, options)
                return backend.call(self.cls, action, options)
            except (CloudApiError, httpx.TransportError) as exc:
                if attempt + 1 == attempts:
                    raise
                if not _transient_read_error(exc):
                    raise
                delay = float(attempt + 1)
                headers = getattr(exc, "headers", {})
                retry = next((v for k, v in headers.items() if k.lower() == "retry-after"), "")
                if retry.isdigit():
                    delay = max(delay, int(retry))
                elif retry:
                    try:
                        delay = max(delay, parsedate_to_datetime(retry).timestamp() - time.time())
                    except (ValueError, TypeError, OverflowError):
                        pass
                if deadline is not None:
                    remaining = deadline - time.monotonic() - delay
                    if remaining <= 0:
                        raise
                    options = {**options, "request_timeout": remaining}
                if self.asynchronous:
                    await asyncio.sleep(delay)
                else:
                    time.sleep(delay)

    async def member(self, member):
        result = await self.native("GetTemplate", self.options(template_id=member["template_id"]))
        item = result.template
        if item.name != member["cloud_name"] or item.team_id != self.team or item.template_type != "default":
            raise ValueError("cloud template identity disagrees with the recorded size")
        runtime = item.runtime_config
        if runtime is UNSET or (runtime.cpu, runtime.memory_size) != (member["cpu"], member["memory_size"]):
            raise ValueError(f"cloud template {member['template_id']} no longer has its registered size")
        return result

    async def write(self, action, template_id, body, *, verify_delete=True):
        # member() has just verified the original physical template in this Team.
        wire = native_template._request(action, self.options(template_id=template_id, body=body))
        if self.asynchronous:
            response = await self.client._transport.request_async(action, **wire)
        else:
            response = self.client._transport.request(action, **wire)
        result = native_template._write_result(action, wire, response)
        if verify_delete and action == "DeleteTemplate" and result.code != "200":
            raise CloudResponseContractError("$.code", result.api_metadata)
        return result

    async def prepare_launch(self, options):
        service = self.client._current_sandboxes
        team, request, timeout = service._prepare("CreateSandbox", options)
        key = service._key
        if key is None:
            if self.asynchronous:
                key = await service._keys.get_async(team, request_timeout=self.timeout)
            else:
                key = service._keys.get(team, request_timeout=self.timeout)
        request["headers"]["X-API-Key"] = key
        return request, timeout

    async def send_launch(self, options, request, timeout):
        service = self.client._current_sandboxes
        if self.asynchronous:
            return await service.send_prepared_async(self.cls, "CreateSandbox", options, request, timeout)
        return service.send_prepared(self.cls, "CreateSandbox", options, request, timeout)

    async def check_names(self, name, names, *, related=None):
        cursor = None
        seen = set()
        while True:
            query = {"maxResults": 100}
            if cursor is not None:
                query["nextToken"] = cursor
            page = await self.native("ListTemplates", self.options(query=query))
            if any(item.name == name or item.name in names or (related is not None and related(item))
                   for item in page.templates):
                raise ValueError("the template name or one of its generated cloud names is already in use")
            cursor = page.next_token
            if cursor is UNSET or not cursor:
                return
            if cursor in seen:
                raise CloudResponseContractError("$.nextToken", page.api_metadata)
            seen.add(cursor)

    async def project(self, family, *, for_start=False):
        if family["state"] in ("cancelled", "deleted"):
            raise CloudApiError(status_code=404, code="TemplateNotFound")
        if for_start and family["state"] != "active":
            raise ValueError(f"template is {family['state']}")
        members = family["members"]
        anchor, default, profiles = None, None, []
        for index, member in enumerate(members):
            removed = (family["operation"] in ("delete", "cancel") and member["operation_state"] == "done")
            result = None
            if member["template_id"] and not removed:
                try:
                    result = await self.member(member)
                except CloudApiError as error:
                    if for_start or error.status_code != 404:
                        raise
                if result is not None:
                    if anchor is None:
                        anchor = result
                    if index == 0:
                        default = result.template
            profiles.append(_profile(member, result.template.status if result else UNSET))
        if not family["default_id"]:
            raise TemplateOperationIncomplete(family)
        if anchor is None:
            if family["state"] not in ("deleting", "cancelling"):
                raise TemplateOperationIncomplete(family)
            # Even the last physical deletion can lose its acknowledgement. Show
            # the stored progress only after a fresh Team-scoped read succeeds.
            page = await self.native("ListTemplates", self.options(query={"maxResults": 1}))
            default = models.TemplateInfo(api_metadata=page.api_metadata, template_id=family["default_id"],
                                          team_id=self.team, template_type="default")
            anchor = models.TemplateGetResult(api_metadata=page.api_metadata, template=default)
        elif default is None:
            default = models.TemplateInfo(api_metadata=anchor.api_metadata, template_id=family["default_id"],
                                          team_id=self.team, template_type="default")
        info = replace(default, name=family["name"], profiles=profiles, management=models.TemplateManagementInfo(
            state=family["state"], operation_id=family["operation_id"]))
        return replace(anchor, template=info)

    async def apply(self, family):
        operation = family["operation"]
        indices = list(range(len(family["members"])))
        if operation in ("delete", "cancel"):
            indices = indices[1:] + [0]
        last_error = None
        for i in indices:
            member = family["members"][i]
            if member["operation_state"] == "done":
                continue
            # The default remains usable for inspection while any child deletion is unresolved.
            if (i == 0 and operation in ("delete", "cancel")
                    and any(m["operation_state"] != "done" for m in family["members"][1:])):
                break
            confirmed_id = member["template_id"]
            if member["operation_state"] in ("unknown", "in_flight"):
                raise TemplateOperationIncomplete(family)
            if operation != "create":
                try:
                    await self.member(member)
                except Exception as error:
                    # Failure of this read precedes any mutation of this member.
                    raise TemplateOperationIncomplete(family) from error
            try:
                granted = await self.reg("claim", family["id"], family["operation_id"], i)
            except Exception as error:
                raise TemplateOperationIncomplete(family) from error
            if not granted:
                continue
            try:
                if operation == "create":
                    native_body = {**family["request"], "name": member["cloud_name"]}
                    native_body["runtimeConfig"] = {**native_body["runtimeConfig"],
                                                    "cpu": member["cpu"], "memorySize": member["memory_size"]}
                    result = await self.native("CreateTemplate", self.options(body=native_body))
                    confirmed_id = result.template.template_id
                elif operation == "update":
                    result = await self.write("UpdateTemplate", confirmed_id, family["request"])
                else:
                    result = await self.write("DeleteTemplate", confirmed_id, UNSET)
            except Exception as error:
                outcome = "failed" if _was_rejected(error) else "unknown"
                try:
                    family = await self.reg("finish", family["id"], family["operation_id"], i, outcome,
                                            confirmed_id, _failure(error))
                except Exception as store_error:
                    raise TemplateOperationIncomplete(family, template_id=confirmed_id or None,
                                                      unrecorded_index=i) from store_error
                last_error = error
                if outcome == "unknown" or i == 0 or error.status_code in (401, 403, 429):
                    raise TemplateOperationIncomplete(family, template_id=confirmed_id or None) from error
                continue
            try:
                family = await self.reg("finish", family["id"], family["operation_id"], i, "done",
                                        confirmed_id, _envelope(result))
            except Exception as error:
                raise TemplateOperationIncomplete(family, template_id=confirmed_id or None,
                                                  unrecorded_index=i) from error
        if family["state"] not in ("active", "deleted", "cancelled"):
            family = await self.reg("lookup", operation_id=family["operation_id"]) or family
        if family["state"] not in ("active", "deleted", "cancelled"):
            raise TemplateOperationIncomplete(family) from last_error
        if operation == "cancel" and not family["default_id"]:
            return None  # No physical write to undo.
        return _recorded_result(family)

    async def create(self, options):
        body = {**options["body"]}
        token = body.pop("clientToken", "")
        name = body["name"]
        rt = body["runtimeConfig"]
        sizes = profile_sizes(rt["cpu"], rt["memorySize"])
        names = physical_names(name, sizes)
        config = body.get("buildConfig") or {}
        auth = (config.get("registryConfig") or {}).get("authConfig") or {}
        if "password" in auth:
            raise ValueError("managed templates cannot store image registry passwords")
        # Validate every native subrequest before reserving the name or sending a write.
        for size, cloud_name in zip(sizes, names):
            candidate = {**body, "name": cloud_name, "runtimeConfig": {**rt, "cpu": size.cpu, "memorySize": size.memory_size}}
            validate_native_request("CreateTemplate", {}, {}, native_template._write_body("CreateTemplate", candidate, self.team))
        members = [dict(cpu=size.cpu, memory_size=size.memory_size, cloud_name=cloud_name,
                        template_id="", operation_state="pending") for size, cloud_name in zip(sizes, names)]
        existing = await self.reg("lookup", client_token=token) if token else None
        if existing is None:
            await self.check_names(name, set(names))
        else:
            await self.native("ListTemplates", self.options(query={"maxResults": 1}))
        family = await self.reg("begin_create", name, token, body, members)
        return await self.apply(family)

    async def template(self, action, options):
        if action == "CreateTemplate":
            return await self.create(options)
        if action == "ListTemplates":
            return await self.listing(action, options)
        family = await self.reg("lookup", template_id=options["path"]["templateId"])
        if family is None:
            if action in ("UpdateTemplate", "DeleteTemplate"):
                template_id = options["path"]["templateId"]
                result = await self.native("GetTemplate", self.options(template_id=template_id))
                item = result.template
                if action == "UpdateTemplate" and item.template_type == "layer":
                    raise PreviewUnsupportedError(action, "Layer templates cannot be updated")
                if looks_managed(item.name):
                    from ._native_profiles import _marked
                    if _marked(item) is not None:
                        raise PreviewUnsupportedError(action, "use a client without template_profile_store for this template")
                    if await self.unresolved_name(item.name):
                        raise PreviewUnsupportedError(action, "the original template creation is unconfirmed")
                wire = native_template._request(action, options)
                send = self.client._transport
                response = (await send.request_async(action, **wire) if self.asynchronous
                            else send.request(action, **wire))
                return native_template._write_result(action, wire, response)
            return await self.native(action, options)
        if action == "GetTemplate":
            return await self.project(family)
        if action == "DeleteTemplate" and family["state"] == "deleted":
            await self.native("ListTemplates", self.options(query={"maxResults": 1}))
            return _recorded_result(family)
        if family["state"] in ("active", "creating") and family["default_id"]:
            await self.member(family["members"][0])
        if action == "UpdateTemplate":
            body = options["body"]
            rt = body.get("runtimeConfig", {})
            if rt is None or rt.keys() & {"cpu", "memorySize"}:
                raise ValueError("a managed template keeps the CPU and memory of each size")
            if "password" in (((body.get("buildConfig") or {}).get("registryConfig") or {}).get("authConfig") or {}):
                raise ValueError("managed templates cannot store image registry passwords")
            validate_native_request(action, {"templateID":options["path"]["templateId"]}, {"teamID":self.team},
                                    native_template._write_body(action, body, self.team))
        else:
            body = {}
        family = await self.reg("begin_change", family["id"], "update" if action == "UpdateTemplate" else "delete", body)
        return await self.apply(family)

    async def sandbox(self, action, options):
        if action == "ListSandboxes":
            return await self.listing(action, options)
        if action == "CreateSandbox":
            service = self.client._current_sandboxes
            service._prepare(action, options)
            body = options["body"]
            if "templateId" not in body and "templateName" not in body:
                return await self.native(action, options)
            # Resolve a public name to one ID first; then check its immutable
            # membership even when a concurrent create publishes between reads.
            if "templateName" in body:
                names = set()
                query = {"maxResults": 100}
                seen = set()
                while True:
                    page = await self.listing("ListTemplates", self.options(query=query))
                    names.update(item.template_id for item in page.templates
                                 if item.name == body["templateName"] and item.template_type == "default")
                    if page.next_token is UNSET or not page.next_token:
                        break
                    if page.next_token in seen:
                        raise CloudResponseContractError("$.nextToken", page.api_metadata)
                    seen.add(page.next_token)
                    query["nextToken"] = page.next_token
                if len(names) != 1:
                    raise ValueError("template_name must match exactly one ordinary template in this Team")
                candidate, = names
            else:
                candidate = body["templateId"]
            family = await self.reg("lookup", template_id=candidate)
            if family is None:
                families = await self.reg("families")
                unresolved = {name for f in families for name in _unresolved_names(f)}
                # The latest snapshot may now contain an ID that just became visible.
                family = next((f for f in families if any(m["template_id"] == candidate for m in f["members"])), None)
                if family is None:
                    if candidate in unresolved:
                        raise PreviewUnsupportedError(action, "the template creation is unconfirmed")
                    if unresolved or looks_managed(candidate):
                        row = await self.native("GetTemplate", self.options(template_id=candidate))
                        if row.template.name in unresolved:
                            raise PreviewUnsupportedError(action, "the template creation is unconfirmed")
                    plain = {**options, "body": {k:v for k,v in body.items() if k != "templateName"}}
                    plain["body"]["templateId"] = candidate
                    return await self.native(action, plain)
            scoped = await self.project(family, for_start=True)
            cpu, memory = options.get("size", (UNSET, UNSET))
            physical = select_template(scoped.template, cpu, memory, launching=True)
            physical_body = {k: v for k, v in body.items() if k not in ("templateName", "templateId")}
            physical_body["templateId"] = physical
            raw = {k: v for k, v in options.items() if k != "size"}
            raw["body"] = physical_body
            # Validate semantic combinations and Team binding before reserving a launch.
            request, timeout = await self.prepare_launch(raw)
            wanted = next(m for m in family["members"] if m["template_id"] == physical)
            expected_sources = {physical, wanted["cloud_name"]}
            await self.reg("check_launch", family["id"], family["operation_id"])
            try:
                sb = await self.send_launch(raw, request, timeout)
            except Exception as exc:
                sid = getattr(exc, "sandbox_id", None)
                if sid or _was_rejected(exc):
                    actual = getattr(exc, "template_id", None)
                    record_id = sid if actual is None or actual in expected_sources else None
                    if record_id:
                        try:
                            await self.reg("record_instance", family["id"], physical, record_id)
                        except Exception as cause:
                            raise TemplateOperationIncomplete(family, sandbox_id=sid, template_id=physical) from cause
                    raise
                raise TemplateOperationIncomplete(family, template_id=physical) from exc
            actual = sb.result.sandbox.template_id
            matches = actual is UNSET or not actual or actual in expected_sources
            if not matches:
                mismatch = CloudResponseContractError("$.templateID", sb.result.api_metadata)
                raise TemplateOperationIncomplete(family, sandbox_id=sb.sandbox_id, template_id=physical) from mismatch
            try:
                await self.reg("record_instance", family["id"], physical, sb.sandbox_id)
            except Exception as exc:
                raise TemplateOperationIncomplete(family, sandbox_id=sb.sandbox_id, template_id=physical) from exc
            return _project_instance(sb, family["default_id"], family["name"])
        result = await self.native(action, options)
        try:
            source = await self.reg("instance", options["path"]["sandboxId"])
        except Exception:
            # The current service already authorized this instance and returned its handle.
            return result
        if _matches_source(result, source):
            return _project_instance(result, source["default_id"], source["name"])
        return result

    async def unresolved_name(self, name):
        families = await self.reg("families")
        return any(name in _unresolved_names(f) for f in families)

    async def listing(self, action, options):
        query = dict(options["query"])
        limit = query.get("maxResults", 20)
        if limit < 1:
            raise ValueError("max_results must be positive")
        family_filter, by_id, unresolved = None, {}, set()
        if action == "ListTemplates":
            families = await self.reg("families")
            by_id = {m["template_id"]: f for f in families for m in f["members"] if m["template_id"]}
            unresolved = {name for f in families for name in _unresolved_names(f)}
        elif "templateId" in query:
            family_filter = await self.reg("lookup", template_id=query["templateId"])
            if family_filter is None:
                raise PreviewUnsupportedError(action, "the service cannot filter instances of an unregistered template")
            query.pop("templateId")
            references = {family_filter["name"]}
            for m in family_filter["members"]:
                references.update((m["cloud_name"], m["template_id"]))
        key = "templates" if action == "ListTemplates" else "sandboxes"
        accepted, seen = [], set()
        while True:
            page = await self.native(action, {**options, "query": {**query, "maxResults": limit - len(accepted)}})
            rows = getattr(page, key)
            if len(rows) > limit - len(accepted):
                raise CloudResponseContractError(f"$.{key}", page.api_metadata)
            if page.next_token and page.next_token is not UNSET and page.next_token in seen:
                raise CloudResponseContractError("$.nextToken", page.api_metadata)
            if action == "ListTemplates":
                for row in rows:
                    family = by_id.get(row.template_id)
                    if family is None:
                        if row.name in unresolved:
                            raise PreviewUnsupportedError(action, "the identity of a template creation is still unconfirmed")
                        accepted.append(row)
                        continue
                    if family["state"] not in ("active", "updating", "deleting") or row.template_id != family["default_id"]:
                        continue
                    # Verify shared tags against every live size. A tag on just the default
                    # is a property of that one physical template.
                    requested = query.get("resourceTags")
                    if requested:
                        matches = True
                        for member in family["members"]:
                            if family["operation"] == "delete" and member["operation_state"] == "done":
                                continue
                            item = (await self.member(member)).template
                            tags = [] if item.resource_tags is UNSET else item.resource_tags
                            if any(not any(("tagKey" not in pair or pair["tagKey"] == tag.tag_key)
                                           and ("tagValue" not in pair or pair["tagValue"] == tag.tag_value)
                                           for tag in tags) for pair in requested):
                                matches = False
                                break
                        if not matches:
                            continue
                    if row.name != family["members"][0]["cloud_name"]:
                        raise ValueError("cloud template name disagrees with the recorded default size")
                    accepted.append(replace(row, name=family["name"], management=models.TemplateManagementInfo(
                        state=family["state"], operation_id=family["operation_id"])))
            else:
                try:
                    sources = await self.reg("instances", [row.sandbox_id for row in rows]) if rows else {}
                except Exception:
                    if family_filter is not None:
                        raise
                    sources = {}
                for row in rows:
                    source = sources.get(row.sandbox_id)
                    if not _matches_source(row, source):
                        if family_filter and source and source["family_id"] == family_filter["id"]:
                            raise PreviewUnsupportedError(action, "the current instance disagrees with its recorded template source")
                        source = None
                    if family_filter is not None:
                        if source is None:
                            if row.template_id is UNSET or not row.template_id or row.template_id in references:
                                raise PreviewUnsupportedError(action, "cannot verify the original template of a visible instance")
                            continue
                        if source["family_id"] != family_filter["id"]:
                            continue
                    accepted.append(_project_instance(row, source["default_id"], source["name"]) if source else row)
            if page.next_token is UNSET or not page.next_token or len(accepted) >= limit:
                return replace(page, **{key: accepted, "max_results": limit})
            seen.add(page.next_token)
            query["nextToken"] = page.next_token

    async def operation(self, operation_id, client_token):
        if bool(operation_id) == bool(client_token):
            raise ValueError("specify exactly one operation_id or client_token")
        # A store reader must separately have a template read capability in this Team.
        await self.native("ListTemplates", self.options(query={"maxResults": 1}))
        family = await self.reg("lookup", operation_id=operation_id or "", client_token=client_token or "")
        if not family:
            raise ValueError("no such template operation in this Team")
        handle = AsyncTemplateOperation if self.asynchronous else TemplateOperation
        return handle(self, family)


def _unresolved_names(family):
    if family["state"] == "creating":
        for member in family["members"]:
            if not member["template_id"] and member["operation_state"] in ("unknown", "in_flight"):
                yield member["cloud_name"]


def _matches_source(result, source):
    if not source:
        return False
    item = result if isinstance(result, models.SandboxInfo) else result.result.sandbox
    raw = item.template_id
    # An explicitly chosen Sandbox ID may later refer to a different instance.
    return raw is UNSET or not raw or raw in (source["physical_id"], source.get("physical_name"))


def _project_instance(result, template_id, name):
    if isinstance(result, models.SandboxInfo):
        return replace(result, template_id=template_id, template_name=name)
    binding = result._binding
    sandbox = replace(binding.sandbox, template_id=template_id, template_name=name)
    result._binding = replace(binding, sandbox=sandbox, result=replace(binding.result, sandbox=sandbox))
    return result


class _Operation:
    def __init__(self, ctx, family):
        self._ctx = ctx
        self._family_id = family["id"]
        self.operation_id = family["operation_id"]
        self.client_token = family["token"]
        self.state = family["state"]
        self.members = tuple(_profile(m) for m in family["members"])

    async def _continue(self, cancel):
        ctx = self._ctx
        await ctx.native("ListTemplates", ctx.options(query={"maxResults": 1}))
        family = await ctx.reg("lookup", operation_id=self.operation_id)
        if not family or self.operation_id != family["operation_id"]:
            raise ValueError("this operation was superseded")
        if cancel:
            family = await ctx.reg("begin_change", self._family_id, "cancel", {})
        return await ctx.apply(family)


class TemplateOperation(_Operation):
    def resume(self):
        return _run_sync(self._continue(False))

    def cancel(self):
        return _run_sync(self._continue(True))


class AsyncTemplateOperation(_Operation):
    async def resume(self):
        return await self._continue(False)

    async def cancel(self):
        return await self._continue(True)


def resolve_id(cls, template_id, team_id, cpu, memory_size, request_timeout, api_headers, *, asynchronous):
    from ._template_sizes import cpu_count, memory_mb

    if cpu is not UNSET:
        cpu_count(cpu)
    if memory_size is not UNSET:
        memory_mb(memory_size)

    async def resolve():
        arguments = dict(team_id=team_id, request_timeout=request_timeout, api_headers=api_headers)
        value = cls.get_info(template_id, **arguments)
        item = (await value if asynchronous else value).template
        selected = select_template(item, cpu, memory_size)
        # A freshly read single template may match an unconfirmed cloud name.
        # It is safe to use a manual lookalike only when the registry excludes it.
        unregistered = item.profiles is UNSET and looks_managed(item.name)
        no_status = item.profiles is not UNSET and any(
            p.template_id == selected and p.status is UNSET for p in item.profiles)
        if unregistered or no_status:
            if unregistered and cls._client._profile_store is None:
                raise PreviewUnsupportedError("ResolveTemplateID", "the membership of this unmarked template cannot be verified")
            timeout, headers = cls._client._options(request_timeout, api_headers)
            ctx = _Context(cls, team_id, timeout, headers, asynchronous)
            if unregistered:
                if await ctx.unresolved_name(item.name) or await ctx.reg("lookup", template_id=selected):
                    raise PreviewUnsupportedError("ResolveTemplateID", "the template's membership changed or is unconfirmed")
            else:
                await ctx.native("GetTemplate", ctx.options(template_id=selected))
        return selected

    return resolve() if asynchronous else _run_sync(resolve())


def get_operation(cls, operation_id, team_id, client_token, request_timeout, api_headers, *, asynchronous):
    if not isinstance(team_id, str) or not team_id.strip():
        raise ValueError("team_id must identify a Team")
    for value in (operation_id, client_token):
        if value is not None and (not isinstance(value, str) or not value.strip()):
            raise ValueError("operation_id and client_token must be nonempty strings")
    if cls._client._profile_store is None:
        raise PreviewUnsupportedError("GetTemplateOperation", "only available for a template created with an explicit profile store")
    timeout, headers = cls._client._options(request_timeout, api_headers)
    task = _Context(cls, team_id, timeout, headers, asynchronous).operation(operation_id, client_token)
    return task if asynchronous else _run_sync(task)


def handles(client, action, options):
    if action == "CreateTemplate":
        body = options["body"]
        rt = body.get("runtimeConfig") or {}
        return body.get("templateType") != "layer" and "cpu" in rt and "memorySize" in rt
    return action in {
        "GetTemplate", "ListTemplates", "UpdateTemplate", "DeleteTemplate",
        "CreateSandbox", "GetSandbox", "ConnectSandbox", "ListSandboxes",
    }


def call(cls, action, options, *, asynchronous):
    ctx = _Context(cls, options["path"]["teamId"], options["request_timeout"], options["headers"], asynchronous)
    if cls._client._profile_store is None:
        from ._native_profiles import dispatch
        task = dispatch(ctx, action, options)
    else:
        task = ctx.template(action, options) if action in native_template.ACTIONS else ctx.sandbox(action, options)
    return task if asynchronous else _run_sync(task)
