"""Group current Sandbox templates using resource tags created with each physical template."""
from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
import re
from uuid import uuid4

from . import _models as models
from . import _preview_templates
from ._common import UNSET
from ._control import CloudApiError, CloudResponseContractError, validate_native_request
from ._model_base import TemplateWriteReceipt
from ._profile_operations import TemplateOperationError, _DeadlineExceeded, _profile, _run_sync, _was_rejected
from ._template_cursor import _prefix_parts
from ._template_sizes import Size, check_fixed_size, looks_managed, parse_size, physical_names, profile_sizes, selected_size
from ._transport import _CredentialLookupFailed, _MissingSigningCredential

SET_TAG = "abx-profile-set"
SIZES_TAG = "abx-profile-sizes"


@dataclass(frozen=True)
class _Family:
    key: str
    name: str
    sizes: tuple[Size, ...]
    names: tuple[str, ...]


def _matches_logical_name(item, name):
    return looks_managed(item.name) and item.name.removesuffix("_d")[4:].rsplit("_", 2)[0] == name


def _has_profile_marker(item):
    return item.template_type == "default" and item.resource_tags is not UNSET and any(
        t.tag_key == SET_TAG and isinstance(t.tag_value, str) and re.fullmatch("[0-9a-f]{32}", t.tag_value)
        for t in item.resource_tags)


def _has_valid_profile_tags(item):
    if not _has_profile_marker(item):
        return False
    markers = [(t.tag_key, t.tag_value) for t in item.resource_tags if t.tag_key in (SET_TAG, SIZES_TAG)]
    values = dict(markers)
    key, plan = values.get(SET_TAG, ""), values.get(SIZES_TAG, "")
    if (len(markers) != 2 or not isinstance(key, str) or not isinstance(plan, str)
            or not re.fullmatch("[0-9a-f]{32}", key)):
        return False
    try:
        sizes = tuple(parse_size(label) for label in plan.split("."))
    except ValueError:
        return False
    return len(sizes) == len(set(sizes)) and tuple(sorted(sizes[1:])) == sizes[1:]


def _marked(item, path="$.template"):
    if not looks_managed(item.name) or not _has_profile_marker(item):
        return None
    markers = [(t.tag_key, t.tag_value) for t in item.resource_tags if t.tag_key in (SET_TAG, SIZES_TAG)]
    values = dict(markers)
    key, plan = values.get(SET_TAG, ""), values.get(SIZES_TAG, "")
    if (len(markers) != 2 or not isinstance(key, str) or not isinstance(plan, str)
            or not re.fullmatch("[0-9a-f]{32}", key)):
        raise CloudResponseContractError(path + ".resourceTags", item.api_metadata)
    try:
        sizes = tuple(parse_size(label) for label in plan.split("."))
    except ValueError as exc:
        raise CloudResponseContractError(path + ".resourceTags", item.api_metadata) from exc
    if len(sizes) != len(set(sizes)) or tuple(sorted(sizes[1:])) != sizes[1:]:
        raise CloudResponseContractError(path + ".resourceTags", item.api_metadata)
    rt = item.runtime_config
    if rt is UNSET or rt.cpu is UNSET or rt.memory_size is UNSET:
        raise CloudResponseContractError(path + ".runtimeConfig", item.api_metadata)
    size = Size(rt.cpu, rt.memory_size)
    if size not in sizes:
        raise CloudResponseContractError(path + ".runtimeConfig", item.api_metadata)
    index = sizes.index(size)
    suffix = f"_{sizes[index].label('_')}" + ("_d" if index == 0 else "")
    if not item.name.endswith(suffix):
        raise CloudResponseContractError(path + ".name", item.api_metadata)
    name = item.name[4:-len(suffix)]
    names = physical_names(name, sizes)
    if names[index] != item.name:
        raise CloudResponseContractError(path + ".name", item.api_metadata)
    return _Family(key, name, sizes, names)


def _public(item, family):
    return replace(item, name=family.name, resource_tags=[
        t for t in item.resource_tags if t.tag_key not in (SET_TAG, SIZES_TAG)])


def _pending(family):
    return [{"cpu": size.cpu, "memory_size": size.memory_size, "cloud_name": name,
             "template_id": "", "operation_state": "pending"}
            for size, name in zip(family.sizes, family.names)]


def _record_write(member, action, receipt):
    if isinstance(receipt.status_code, int):
        member.setdefault("writes", []).append(TemplateWriteReceipt(action=action, template_id=member["template_id"] or UNSET,
                                                                   request_id=receipt.request_id, status_code=receipt.status_code))


def _writes(members):
    # The default create is first; parallel member creates are presented in specification order.
    receipts = [w for m in members for w in m.get("writes", ())]
    return tuple([w for w in receipts if w.action != "DeleteTemplate"]
                 + [w for m in [*members[1:], members[0]] for w in m.get("writes", ()) if w.action == "DeleteTemplate"])


def _operation_error(members, *causes, failed_id=None, creation_marker=None):
    unknown_create = any(m["operation_state"] == "unknown" and not m["template_id"] for m in members)
    return TemplateOperationError(
        members[0]["template_id"] or None,
        remaining_template_ids=[m["template_id"] for m in members if m["template_id"] and m["operation_state"] not in ("updated", "deleted")],
        failed_template_id=failed_id,
        missing_sizes=[(m["cpu"], m["memory_size"]) for m in members
                       if not m["template_id"] and m["operation_state"] in ("missing", "unknown")],
        creation_marker=creation_marker if unknown_create else None,
        causes=causes, template_writes=_writes(members))


async def _pages(ctx, query):
    request = ctx.options(query=dict(query))
    seen = {query.get("nextToken")}
    while True:
        page = await ctx.native("ListTemplates", request)
        yield page
        token = page.next_token
        if token is UNSET or not token:
            break
        if token in seen:
            raise CloudResponseContractError("$.nextToken", page.api_metadata)
        seen.add(token)
        request["query"]["nextToken"] = token


async def _selection_candidate(ctx, item, known=None):
    runtime = item.runtime_config
    if runtime is not UNSET and runtime.cpu is not UNSET and runtime.memory_size is not UNSET:
        return item
    if known is not None and known.template_id == item.template_id:
        return replace(item, runtime_config=known.runtime_config)
    detail = (await ctx.native("GetTemplate", ctx.options(template_id=item.template_id))).template
    if detail.name != item.name:
        raise CloudResponseContractError("$.template.name", detail.api_metadata)
    return detail


async def _members(ctx, family, anchor, *, check_missing=False, selected_names=None, display_only=False):
    rows = {anchor.name: anchor}
    if len(family.sizes) == 1:
        return rows, set()
    conflicts = set()
    names_by_id = {anchor.template_id: anchor.name}

    async def collect(query, *, inspect_names=False):
        async for page in _pages(ctx, query):
            for index, item in enumerate(page.templates):
                if selected_names is not None and item.name not in selected_names:
                    # An unselected size may drift, but cannot share a selected ID.
                    if names_by_id.setdefault(item.template_id, item.name) not in selected_names:
                        continue
                tags = () if item.resource_tags is UNSET else item.resource_tags
                if not any(t.tag_key == SET_TAG and t.tag_value == family.key for t in tags):
                    # Reused names alone never authorize modifying a template.
                    if selected_names is not None:
                        raise ValueError("template profile membership is inconsistent")
                    if inspect_names and item.name in family.names:
                        conflicts.add(item.name)
                    continue
                if selected_names is None or item.name in selected_names:
                    try:
                        item = await _selection_candidate(ctx, item, rows.get(item.name))
                    except CloudApiError as exc:
                        if display_only and not isinstance(exc, CloudResponseContractError) and exc.status_code == 404:
                            continue
                        raise
                try:
                    member = _marked(item, f"$.templates[{index}]")
                except CloudResponseContractError:
                    if display_only:
                        continue
                    raise
                if display_only and member != family:
                    continue
                if member != family or item.team_id != ctx.team:
                    raise ValueError("template profile membership is inconsistent")
                previous = rows.setdefault(item.name, item)
                if previous.template_id != item.template_id:
                    raise ValueError("multiple physical IDs for the same template size")
                if names_by_id.setdefault(item.template_id, item.name) != item.name:
                    raise ValueError("one physical template ID identifies multiple sizes")

    await collect({"maxResults": 100, "resourceTags": [{"tagKey": SET_TAG, "tagValue": family.key}]})
    if check_missing and len(rows) != len(family.sizes):
        await collect({"maxResults": 100}, inspect_names=True)
    return rows, conflicts


async def _create(ctx, options, sizes):
    body = options["body"]
    names = physical_names(body["name"], sizes)
    family = _Family(uuid4().hex, body["name"], sizes, names)
    plan = ".".join(size.label() for size in sizes)
    tags = body.get("resourceTags", [])
    tags = [*tags, {"tagKey": SET_TAG, "tagValue": family.key}, {"tagKey": SIZES_TAG, "tagValue": plan}]
    # Convert the shared inputs once. Each request varies only in name and size.
    wire = _preview_templates._write_body("CreateTemplate", {**body, "resourceTags": tags}, ctx.team)
    validate_native_request("CreateTemplate", {}, {}, wire)
    requests = [ctx.options(body={**wire, "name": name,
                    "runtimeConfig": {**wire["runtimeConfig"], "cpu": size.cpu, "memorySize": size.memory_size}})
                for size, name in zip(sizes, names)]
    async for page in _pages(ctx, {"maxResults": 100}):
        for item in page.templates:
            if item.name == family.name or item.name in names:
                raise ValueError("the template name or one of its generated cloud names is already in use")
            if _matches_logical_name(item, family.name):
                if _has_valid_profile_tags(item):
                    try:
                        item = await _selection_candidate(ctx, item)
                    except CloudApiError as exc:
                        if not isinstance(exc, CloudResponseContractError) and exc.status_code == 404:
                            continue
                        raise
                if _marked(item) is not None:
                    raise ValueError("the template name or one of its generated cloud names is already in use")

    members = _pending(family)

    async def create_member(index):
        member = members[index]
        try:
            result = await ctx.native("CreateTemplate", requests[index])
        except _DeadlineExceeded:
            raise
        except (Exception, asyncio.CancelledError, KeyboardInterrupt) as error:
            member["operation_state"] = "failed" if _was_rejected(error) else "unknown"
            if isinstance(error, CloudApiError):
                _record_write(member, "CreateTemplate", error)
            raise
        member.update(template_id=result.template.template_id, operation_state="done")
        _record_write(member, "CreateTemplate", result.api_metadata)
        return result

    try:
        first = await create_member(0)
    except (asyncio.CancelledError, KeyboardInterrupt) as exc:
        raise _operation_error(members, exc, creation_marker=family.key) from exc
    except Exception as exc:
        if _was_rejected(exc) or isinstance(exc, _DeadlineExceeded):
            raise
        raise _operation_error(members, exc, creation_marker=family.key) from exc

    failures = []
    if len(members) > 1:
        indices = range(1, len(members))
        try:
            if ctx.asynchronous:
                results = await asyncio.gather(*(create_member(i) for i in indices), return_exceptions=True)
            else:
                with ThreadPoolExecutor(max_workers=len(indices)) as pool:
                    futures = [pool.submit(_run_sync, create_member(i)) for i in indices]
                results = [future.exception() for future in futures]
        except (asyncio.CancelledError, KeyboardInterrupt) as exc:
            raise _operation_error(members, exc, creation_marker=family.key) from exc
        failures = [r for r in results if isinstance(r, BaseException)]
    if not failures:
        return replace(first, api_metadata=replace(first.api_metadata, template_writes=_writes(members)),
                       template=replace(first.template, name=family.name,
                                               profiles=[_profile(m) for m in members]))
    if isinstance(failures[0], (asyncio.CancelledError, KeyboardInterrupt)):
        raise _operation_error(members, *failures, creation_marker=family.key) from failures[0]

    # Only successful create receipts authorize a compensating delete.
    failed_id = None
    for member in [*members[1:], members[0]]:
        if member["operation_state"] != "done":
            continue
        if member is members[0] and any(m["operation_state"] in ("done", "unknown") for m in members[1:]):
            break
        try:
            cleanup = await ctx.write("DeleteTemplate", member["template_id"], UNSET)
            _record_write(member, "DeleteTemplate", cleanup.api_metadata)
        except (Exception, asyncio.CancelledError, KeyboardInterrupt) as exc:
            if isinstance(exc, CloudApiError):
                _record_write(member, "DeleteTemplate", exc)
            failures.append(exc)
            failed_id = failed_id or member["template_id"]
            if isinstance(exc, (_DeadlineExceeded, asyncio.CancelledError, KeyboardInterrupt)):
                break
        else:
            member["operation_state"] = "deleted"
    raise _operation_error(members, *failures, failed_id=failed_id, creation_marker=family.key) from failures[0]


def _observed_members(family, rows, state):
    members = _pending(family)
    for member in members:
        row = rows.get(member["cloud_name"])
        if row is None:
            member["operation_state"] = "missing"
        else:
            member.update(template_id=row.template_id, operation_state=state)
    return members


async def _details(ctx, family, anchor, *, action):
    rows, conflicts = await _members(ctx, family, anchor.template, check_missing=action == "DeleteTemplate")
    members = _observed_members(family, rows, "done" if action in ("GetTemplate", "ListSandboxes") else "pending")
    if conflicts:
        raise _operation_error(members)
    default = rows.get(family.names[0])
    if default is None:
        raise _operation_error(members)
    if action == "GetTemplate" and any(member["operation_state"] == "missing" for member in members):
        raise _operation_error(members)
    if action != "GetTemplate":
        return None, members
    if default.template_id != anchor.template.template_id:
        result = await ctx.native("GetTemplate", ctx.options(template_id=default.template_id))
        default = result.template
        if _marked(default) != family or default.name != family.names[0]:
            raise CloudResponseContractError("$.template.resourceTags", default.api_metadata)
        rows[default.name] = default
        anchor = result
    profiles = [_profile(m, rows[m["cloud_name"]].status if m["cloud_name"] in rows else UNSET)
                for m in members]
    public = replace(_public(default, family), profiles=profiles)
    return replace(anchor, template=public), members


async def _template(ctx, action, options):
    if action == "CreateTemplate":
        body = options["body"]
        runtime = body.get("runtimeConfig") or {}
        sizes = ()
        if (body.get("templateType", "default") == "default" and ctx.team is not UNSET
                and body.get("name") and "cpu" in runtime and "memorySize" in runtime):
            sizes = profile_sizes(runtime["cpu"], runtime["memorySize"])
        if not sizes:
            wire = _preview_templates._write_body(action, body, ctx.team)
            return await ctx.native(action, {**options, "body": wire})
        if any(t.get("tagKey") in (SET_TAG, SIZES_TAG) for t in body.get("resourceTags", [])):
            raise ValueError(f"{SET_TAG} and {SIZES_TAG} are reserved multi-size tags")
        return await _create(ctx, options, sizes)
    if action == "ListTemplates":
        return await _list_templates(ctx, options)
    if action == "UpdateTemplate":
        body = _preview_templates._write_body(action, options["body"], ctx.team)
        options = {**options, "body": body}
    template_id = options["path"]["templateId"]
    anchor = await ctx.native("GetTemplate", ctx.options(template_id=template_id))
    try:
        family = _marked(anchor.template)
    except CloudResponseContractError:
        if action == "GetTemplate":
            return anchor
        raise
    if family is None:
        if action == "GetTemplate":
            return anchor
        return await ctx.write(action, template_id, options["body"])
    detail, members = await _details(ctx, family, anchor, action=action)
    if action == "GetTemplate":
        return detail
    updating = action == "UpdateTemplate"
    body = options["body"]
    if updating:
        runtime = body.get("runtimeConfig", {})
        if runtime is None or runtime.keys() & {"cpu", "memorySize"}:
            raise ValueError("a multi-size template keeps the CPU and memory of each size")
    missing = any(member["operation_state"] == "missing" for member in members)
    if updating and missing:
        raise _operation_error(members)
    indices = range(len(members)) if updating else [*range(1, len(members)), 0]
    first_result = None
    for index in indices:
        member = members[index]
        if member["operation_state"] == "missing":
            continue
        if index == 0 and missing:
            raise _operation_error(members)
        try:
            result = await ctx.write(action, member["template_id"], body)
        except (Exception, asyncio.CancelledError, KeyboardInterrupt) as exc:
            if isinstance(exc, CloudApiError):
                _record_write(member, action, exc)
            raise _operation_error(members, exc, failed_id=member["template_id"]) from exc
        _record_write(member, action, result.api_metadata)
        member["operation_state"] = "updated" if updating else "deleted"
        if index == 0:
            first_result = result
    metadata = replace(first_result.api_metadata, template_writes=_writes(members))
    if updating:
        return replace(first_result, api_metadata=metadata, template=replace(first_result.template, name=family.name))
    return models.OperationSuccessResult(api_metadata=metadata, extra_fields=first_result.extra_fields, **dict(first_result))


def _with_item(result, item):
    if isinstance(result, models.SandboxInfo):
        return item
    binding = result._binding
    result._binding = replace(binding, sandbox=item, result=replace(binding.result, sandbox=item))
    return result


def _matches_user_tags(row, filters):
    for tag in filters:
        if not any(("tagKey" not in tag or tag["tagKey"] == item.tag_key)
                   and ("tagValue" not in tag or tag["tagValue"] == item.tag_value)
                   for item in row.resource_tags):
            return False
    return True


def _template_prefix_query(query, prefix):
    # Ordinary names and managed cloud names use separate native prefix queries.
    phase, token = _prefix_parts(query.get("nextToken") or "")
    if token:
        query["nextToken"] = token
    if phase == "managed":
        query["prefix"] = "abx_" + prefix
        if not token:
            del query["nextToken"]
    return phase


async def _list_templates(ctx, options):
    query = dict(options["query"])
    prefix = query.get("prefix")
    phase = _template_prefix_query(query, prefix) if prefix else None
    page = await ctx.native("ListTemplates", {**options, "query": query})
    token = page.next_token
    if phase:
        if isinstance(token, str) and token:
            token = f"tpl:{phase}:{token}"
        elif phase == "ordinary":
            token = "tpl:managed:"
    accepted = []
    for item in page.templates:
        if looks_managed(item.name) and _has_valid_profile_tags(item):
            try:
                item = await _selection_candidate(ctx, item)
            except CloudApiError as exc:
                if not isinstance(exc, CloudResponseContractError) and exc.status_code == 404:
                    continue
                raise
        try:
            family = _marked(item)
        except CloudResponseContractError:
            # The POP row is valid even if it can no longer be grouped.
            family = None
        if phase:
            source, name = ("ordinary", item.name) if family is None else ("managed", family.name)
            if source != phase or not isinstance(name, str) or not name.startswith(prefix):
                continue
        if family is None:
            accepted.append(item)
            continue
        if item.name != family.names[0]:
            continue
        if requested := query.get("resourceTags"):
            rows, _ = await _members(ctx, family, item, display_only=True)
            if len(rows) != len(family.sizes) or not all(_matches_user_tags(row, requested) for row in rows.values()):
                continue
        accepted.append(_public(item, family))
    return replace(page, templates=accepted, next_token=token)


async def _sandbox_sources(ctx, match_id, *, allow_exact=False):
    try:
        anchor = await ctx.native("GetTemplate", ctx.options(template_id=match_id))
    except CloudApiError as exc:
        if allow_exact and exc.status_code == 404 and exc.code == "TemplateNotFound":
            return None
        raise
    template = anchor.template
    family = _marked(template)
    if family is None:
        if allow_exact:
            return None
        return template.template_id, template.name, {template.template_id: template.name}
    _, members = await _details(ctx, family, anchor, action="ListSandboxes")
    if any(not m["template_id"] for m in members):
        raise _operation_error(members)
    return members[0]["template_id"], family.name, {m["template_id"]: m["cloud_name"] for m in members}


async def _find_template(ctx, name, *, managed_only=False, selecting_size=False):
    if not name:
        return None
    managed = "abx_" + name + "_"
    found = None
    for prefix in ([managed] if managed_only else [name, managed]):
        async for page in _pages(ctx, {"prefix": prefix, "maxResults": 100}):
            for item in page.templates:
                if not selecting_size and item.template_type == "layer":
                    continue
                managed_default = _matches_logical_name(item, name) and item.name.endswith("_d") and _has_profile_marker(item)
                if item.name != name and not managed_default:
                    continue
                if selecting_size or (managed_default and _has_valid_profile_tags(item)):
                    try:
                        item = await _selection_candidate(ctx, item)
                    except CloudApiError as exc:
                        if not selecting_size and not isinstance(exc, CloudResponseContractError) and exc.status_code == 404:
                            continue
                        raise
                try:
                    family = _marked(item)
                except CloudResponseContractError:
                    if managed_only or not selecting_size:
                        continue
                    raise
                if family is None:
                    if managed_only or item.name != name:
                        continue
                elif item.name != family.names[0] or family.name != name:
                    continue
                if found is not None and found.template_id != item.template_id:
                    raise ValueError("template_name matches multiple templates in the specified Team")
                found = item
    return found


async def _sandbox(ctx, action, options):
    try:
        return await _sandbox_launch(ctx, action, options)
    except _DeadlineExceeded as exc:
        raise CloudApiError(message="Cloud request transport failed", cause=exc) from None


async def _sandbox_launch(ctx, action, options):
    body = options["body"]
    has_name = "templateName" in body
    name = body.get("templateName")
    keyed = "Idempotency-Key" in options.get("header", {})
    ctx.client._current_sandboxes._prepare(action, options)
    state = None
    if "size" not in options:
        if not has_name:
            return await ctx.native(action, options)
        if not keyed:
            state = {}
            try:
                return await ctx.native(action, {**options, "_state": state})
            except CloudApiError as exc:
                if (isinstance(exc, CloudResponseContractError) or exc.status_code != 404
                        or "api_key" not in state or not name or ctx.client._use_team_key_resources):
                    raise
                try:
                    source = await _find_template(ctx, name, managed_only=True, selecting_size=False)
                except (CloudApiError, _CredentialLookupFailed, _MissingSigningCredential) as lookup_exc:
                    ignored = isinstance(lookup_exc, (_CredentialLookupFailed, _MissingSigningCredential)) or (
                        not isinstance(lookup_exc, CloudResponseContractError)
                        and lookup_exc.status_code in (400, 401, 403)
                    )
                    if ignored:
                        raise exc from None
                    raise
                if source is None:
                    raise exc from None
        else:
            # A keyed call in Team Key mode keeps the gateway selector independent of ambient RAM.
            if not name or ctx.client._use_team_key_resources:
                return await ctx.native(action, options)
            try:
                source = await _find_template(ctx, name, managed_only=True, selecting_size=False)
            except (CloudApiError, _CredentialLookupFailed, _MissingSigningCredential) as lookup_exc:
                ignored = isinstance(lookup_exc, (_CredentialLookupFailed, _MissingSigningCredential)) or (
                    not isinstance(lookup_exc, CloudResponseContractError) and lookup_exc.status_code == 400
                )
                if ignored:
                    return await ctx.native(action, options)
                raise
            if source is None:
                return await ctx.native(action, options)
    elif has_name:
        source = await _find_template(ctx, name, selecting_size=True)
        if source is None:
            raise ValueError("template_name must match exactly one template in the specified Team")
    elif "templateId" in body:
        source = (await ctx.native("GetTemplate", ctx.options(template_id=body["templateId"]))).template
    else:
        return await ctx.native(action, options)

    family = _marked(source)
    if family:
        chosen = selected_size(family.sizes, options.get("size"))
        chosen_name = family.names[family.sizes.index(chosen)]
        default_name = family.names[0]
        rows = {source.name: source}
        if chosen_name not in rows or default_name not in rows:
            rows, _ = await _members(ctx, family, source, selected_names={source.name, default_name, chosen_name})
        member = rows.get(chosen_name)
        default_row = rows.get(default_name)
        if member is None or default_row is None:
            raise TemplateOperationError(default_row.template_id if default_row is not None else None)
        default = default_row.template_id
        public_name = family.name
    else:
        check_fixed_size(source, options.get("size"))
        member = source
        default, public_name = member.template_id, member.name
    raw = {k: v for k, v in options.items() if k != "size"}
    if state is not None:
        raw["_state"] = state
    raw["body"] = {k: v for k, v in body.items() if k != "templateName"}
    raw["body"]["templateId"] = member.template_id
    result = await ctx.native(action, raw)
    item = result.result.sandbox
    if (family or item.template_id not in (UNSET, "")) and item.template_id not in (member.template_id, member.name):
        error = CloudResponseContractError("$.templateID", result.result.api_metadata)
        error.sandbox_id = result.sandbox_id
        error.template_id = member.template_id
        raise error
    if family:
        item = replace(item, template_id=default, template_name=public_name)
    return _with_item(result, item)


async def dispatch(ctx, action, options):
    if action in _preview_templates.ACTIONS:
        return await _template(ctx, action, options)
    return await _sandbox(ctx, action, options)
