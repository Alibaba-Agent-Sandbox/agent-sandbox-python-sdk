"""Group current Sandbox templates using resource tags created with each physical template."""
from __future__ import annotations

from dataclasses import dataclass, replace
import re
from uuid import uuid4

from alibabacloud_credentials.exceptions import CredentialException
import httpx

from . import _models as models
from . import _preview_templates
from ._common import UNSET
from ._control import CloudApiError, CloudResponseContractError, validate_native_request
from ._profile_operations import TemplateOperationIncomplete, _failure, _profile, _project_instance, _was_rejected
from ._template_sizes import Size, cpu_count, looks_managed, memory_mb, physical_names, profile_sizes, select_template
from ._transport import PreviewUnsupportedError

SET_TAG = "abx-profile-set"
SIZES_TAG = "abx-profile-sizes"
_DEFAULT = "abx:profile-default"
_PHYSICAL = "abx:profile-physical"
_NAME = "abx:profile-name"
_SOURCE_KEYS = {_DEFAULT, _PHYSICAL, _NAME}


@dataclass(frozen=True)
class _Family:
    key: str
    name: str
    sizes: tuple[Size, ...]
    names: tuple[str, ...]


def _matches_logical_name(item, name):
    return looks_managed(item.name) and item.name.removesuffix("_d")[4:].rsplit("_", 2)[0] == name


def _marked(item):
    tags = item.resource_tags if item.resource_tags is not UNSET else ()
    markers = [(t.tag_key, t.tag_value) for t in tags if t.tag_key in (SET_TAG, SIZES_TAG)]
    if not markers:
        return None
    values = dict(markers)
    key, plan = values.get(SET_TAG, ""), values.get(SIZES_TAG, "")
    if (len(markers) != 2 or not isinstance(key, str) or not isinstance(plan, str)
            or not re.fullmatch("[0-9a-f]{32}", key) or len(plan) > 128
            or not re.fullmatch(r"[1-9][0-9]*x[1-9][0-9]*(?:\.[1-9][0-9]*x[1-9][0-9]*)*", plan)):
        raise ValueError("invalid multi-size template tags")
    pairs = (pair.split("x") for pair in plan.split("."))
    sizes = tuple(Size(cpu_count(int(cpu)), memory_mb(int(memory))) for cpu, memory in pairs)
    if (len(sizes) != len(set(sizes)) or tuple(sorted(sizes[1:])) != sizes[1:]
            or any(s.cpu >= 2**63 for s in sizes)):
        raise ValueError("invalid multi-size template sizes")
    rt = item.runtime_config
    if (item.template_type != "default" or not looks_managed(item.name) or rt is UNSET
            or rt.cpu is UNSET or rt.memory_size is UNSET):
        raise ValueError("multi-size template name, type or physical size is missing")
    size = Size(rt.cpu, rt.memory_size)
    if size not in sizes:
        raise ValueError("multi-size template does not match its physical size")
    index = sizes.index(size)
    suffix = f"_{sizes[index].cpu}_{sizes[index].memory_size}" + ("_d" if index == 0 else "")
    if not item.name.endswith(suffix):
        raise ValueError("multi-size template name does not match its physical size")
    name = item.name[4:-len(suffix)]
    names = physical_names(name, sizes)
    if names[index] != item.name:
        raise ValueError("invalid physical template name")
    return _Family(key, name, sizes, names)


def _public(item, family):
    return replace(item, name=family.name, resource_tags=[
        t for t in item.resource_tags if t.tag_key not in (SET_TAG, SIZES_TAG)])


def _pending(family):
    return [{"cpu": size.cpu, "memory_size": size.memory_size, "cloud_name": name,
             "template_id": "", "operation_state": "pending"}
            for size, name in zip(family.sizes, family.names)]


def _incomplete(members, cause=None):
    # No remote operation resource exists in the service. Keep the original
    # physical IDs, even when an error interrupts the very first request.
    exc = TemplateOperationIncomplete({"operation_id": None, "token": None, "members": members},
                                      template_id=members[0]["template_id"] or None)
    if cause is None:
        raise exc
    raise exc from cause


def _failed(member, error):
    member["operation_state"] = "failed" if _was_rejected(error) else "unknown"
    member["error"] = _failure(error)


async def _pages(ctx, action, query):
    request = ctx.options(query=dict(query))
    seen = set()
    while True:
        page = await ctx.native(action, request)
        yield page
        token = page.next_token
        if token is UNSET or not token:
            break
        if token in seen:
            raise CloudResponseContractError("$.nextToken", page.api_metadata)
        seen.add(token)
        request["query"]["nextToken"] = token


async def _members(ctx, family, anchor, *, check_missing=False):
    rows = {anchor.name: anchor}
    conflicts = set()

    async def collect(query, *, inspect_names=False):
        async for page in _pages(ctx, "ListTemplates", query):
            for item in page.templates:
                tags = () if item.resource_tags is UNSET else item.resource_tags
                if not any(t.tag_key == SET_TAG and t.tag_value == family.key for t in tags):
                    # Reused names alone never authorize modifying a template.
                    if inspect_names and item.name in family.names:
                        conflicts.add(item.name)
                    continue
                if _marked(item) != family or item.team_id != ctx.team:
                    raise ValueError("template profile membership is inconsistent")
                previous = rows.setdefault(item.name, item)
                if previous.template_id != item.template_id:
                    raise ValueError("multiple physical IDs for the same template size")

    await collect({"maxResults": 100, "resourceTags": [{"tagKey": SET_TAG, "tagValue": family.key}]})
    if check_missing and len(rows) != len(family.sizes):
        await collect({"maxResults": 100}, inspect_names=True)
    return rows, conflicts


async def _create(ctx, options):
    body = options["body"]
    if "clientToken" in body:
        raise PreviewUnsupportedError("CreateTemplate", "this service does not support idempotent template creation")
    rt = body["runtimeConfig"]
    sizes = profile_sizes(rt["cpu"], rt["memorySize"])
    names = physical_names(body["name"], sizes)
    family = _Family(uuid4().hex, body["name"], sizes, names)
    plan = ".".join(f"{size.cpu}x{size.memory_size}" for size in sizes)
    tags = body.get("resourceTags", [])
    if len(plan) > 128 or len(tags) > 18:
        raise ValueError("multi-size templates support a 128-character size list and up to 18 user tags")
    if any(t.get("tagKey") in (SET_TAG, SIZES_TAG) for t in tags):
        raise ValueError(f"{SET_TAG} and {SIZES_TAG} are reserved multi-size tags")
    tags = [*tags, {"tagKey": SET_TAG, "tagValue": family.key}, {"tagKey": SIZES_TAG, "tagValue": plan}]
    requests = []
    for size, name in zip(sizes, names):
        value = {**body, "name": name, "resourceTags": tags,
                 "runtimeConfig": {**rt, "cpu": size.cpu, "memorySize": size.memory_size}}
        wire = _preview_templates._write_body("CreateTemplate", value, ctx.team)
        validate_native_request("CreateTemplate", {}, {}, wire)
        requests.append(ctx.options(body=value))
    def same_logical_template(item):
        return _matches_logical_name(item, family.name) and _marked(item) is not None

    await ctx.check_names(family.name, set(names), related=same_logical_template)
    members = _pending(family)
    first = None
    for member, request in zip(members, requests):
        try:
            result = await ctx.native("CreateTemplate", request)
        except Exception as exc:
            _failed(member, exc)
            _incomplete(members, exc)
        if first is None:
            first = result
        member.update(template_id=result.template.template_id, operation_state="done")
    return replace(first, template=replace(first.template, name=family.name))


async def _details(ctx, family, anchor, *, deleting=False, full_detail=False):
    rows, conflicts = await _members(ctx, family, anchor.template, check_missing=deleting)
    members = _pending(family)
    for member in members:
        row = rows.get(member["cloud_name"])
        if row is not None:
            member.update(template_id=row.template_id, operation_state="done")
        else:
            member["operation_state"] = "missing"
        if member["cloud_name"] in conflicts:
            member.update(operation_state="failed", error={"code": "TemplateIdentityConflict"})
    if conflicts:
        _incomplete(members)
    default = rows.get(family.names[0])
    if default is None:
        _incomplete(members)
    if full_detail and default.template_id != anchor.template.template_id:
        result = await ctx.native("GetTemplate", ctx.options(template_id=default.template_id))
        default = result.template
        if _marked(default) != family or default.name != family.names[0]:
            raise ValueError("default template membership changed")
        rows[default.name] = default
        anchor = result
    state = "active" if len(rows) == len(members) else "incomplete"
    profiles = [_profile(m, rows[m["cloud_name"]].status if m["cloud_name"] in rows else UNSET)
                for m in members]
    public = replace(_public(default, family), profiles=profiles,
                     management=models.TemplateManagementInfo(state=state))
    return replace(anchor, template=public), members


async def _template(ctx, action, options):
    if action == "CreateTemplate":
        return await _create(ctx, options)
    if action == "ListTemplates":
        return await _list_templates(ctx, options)
    _preview_templates._request(action, options)  # Reject unavailable inputs before any cloud lookup.
    template_id = options["path"]["templateId"]
    anchor = await ctx.native("GetTemplate", ctx.options(template_id=template_id))
    family = _marked(anchor.template)
    if family is None:
        if action == "GetTemplate":
            return anchor
        if action == "UpdateTemplate" and anchor.template.template_type == "layer":
            raise PreviewUnsupportedError(action, "Layer templates cannot be updated")
        if looks_managed(anchor.template.name):
            # Old SDK-generated names have no membership markers. Only the
            # original explicitly configured store can distinguish them.
            raise PreviewUnsupportedError(action, "cannot verify the membership of this unmarked template. Use the original configuration if it was created with a profile store")
        return await ctx.write(action, template_id, options["body"], verify_delete=False)
    detail, members = await _details(ctx, family, anchor, deleting=action == "DeleteTemplate",
                                     full_detail=action == "GetTemplate")
    if action == "GetTemplate":
        return detail
    updating = action == "UpdateTemplate"
    body = options["body"]
    if updating:
        runtime = body.get("runtimeConfig", {})
        if runtime is None or runtime.keys() & {"cpu", "memorySize"}:
            raise ValueError("a multi-size template keeps the CPU and memory of each size")
        wire = _preview_templates._request(action, options)
        validate_native_request(action, wire["path"], wire["query"], wire["body"])
        if detail.template.management.state != "active":
            _incomplete(members)
    indices = list(range(len(members))) if updating else [*range(1, len(members)), 0]
    for member in members:
        member["operation_state"] = "pending" if member["template_id"] else "missing"
    first_result = None
    failure = None
    for i in indices:
        member = members[i]
        if not member["template_id"]:
            continue
        if i == 0 and failure and not updating:
            break
        physical = member["template_id"]
        try:
            checked = await ctx.native("GetTemplate", ctx.options(template_id=physical))
            if _marked(checked.template) != family or checked.template.name != member["cloud_name"]:
                raise ValueError("physical template membership changed")
        except Exception as exc:
            member["error"] = _failure(exc)
            _incomplete(members, exc)
        try:
            result = await ctx.write(action, physical, body)
        except Exception as exc:
            _failed(member, exc)
            failure = exc
            if member["operation_state"] == "unknown" or (isinstance(exc, CloudApiError)
                    and exc.status_code in (401, 403, 429)):
                break
        else:
            member["operation_state"] = "done"
            if i == 0:
                first_result = result
    if failure is not None:
        _incomplete(members, failure)
    if updating:
        return replace(first_result, template=replace(first_result.template, name=family.name))
    return first_result


async def _verified_source(ctx, item, expected=None, cache=None):
    metadata = item.metadata
    if metadata is UNSET or not _SOURCE_KEYS.issubset(metadata):
        return None
    default, physical, name = (metadata[k] for k in (_DEFAULT, _PHYSICAL, _NAME))
    if (not all(isinstance(v, str) and v for v in (default, physical, name))
            or not isinstance(item.template_id, str)
            or (item.template_id != physical and not looks_managed(item.template_id))):
        return None
    if expected is None:
        try:
            if cache is not None and physical in cache:
                expected = cache[physical]
            else:
                anchor = await ctx.native("GetTemplate", ctx.options(template_id=physical))
                family = _marked(anchor.template)
                if family is not None:
                    detail, _ = await _details(ctx, family, anchor)
                    expected = detail.template
                if cache is not None:
                    cache[physical] = expected
                    if expected is not None:
                        for member in expected.profiles:
                            if member.template_id is not UNSET:
                                cache[member.template_id] = expected
        except (CloudApiError, CredentialException, httpx.TransportError, TemplateOperationIncomplete, ValueError):
            return None
    if expected is None or expected.name != name or expected.template_id != default:
        return None
    for profile in expected.profiles:
        if profile.template_id == physical:
            physical_name = f"abx_{name}_{profile.cpu}_{profile.memory_size}" + ("_d" if default == physical else "")
            if item.template_id in (physical, physical_name):
                return expected
    return None


def _hide_source(item):
    if item.metadata is UNSET or not _SOURCE_KEYS.intersection(item.metadata):
        return item
    return replace(item, metadata={k: v for k, v in item.metadata.items() if k not in _SOURCE_KEYS})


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


async def _list_templates(ctx, options):
    query = dict(options["query"])
    size = query.get("maxResults", 20)
    accepted, seen = [], set()
    while True:
        query["maxResults"] = size - len(accepted)
        page = await ctx.native("ListTemplates", {**options, "query": query})
        for item in page.templates:
            family = _marked(item)
            if family is None:
                accepted.append(item)
                continue
            if item.name != family.names[0]:
                continue
            if requested := query.get("resourceTags"):
                rows, _ = await _members(ctx, family, item)
                if len(rows) != len(family.sizes) or not all(_matches_user_tags(row, requested) for row in rows.values()):
                    continue
            accepted.append(_public(item, family))
        token = page.next_token
        if token is UNSET or not token or len(accepted) == size:
            return replace(page, templates=accepted, max_results=size)
        if token in seen:
            raise CloudResponseContractError("$.nextToken", page.api_metadata)
        seen.add(token)
        query["nextToken"] = token


async def _list_sandboxes(ctx, options):
    query = dict(options["query"])
    match_id = query.pop("templateId", None)
    expected, candidates = None, set()
    if match_id is not None:
        ctx.client._current_sandboxes._prepare("ListSandboxes", {**options, "query": query})
        anchor = await ctx.native("GetTemplate", ctx.options(template_id=match_id))
        family = _marked(anchor.template)
        if family is None:
            raise PreviewUnsupportedError("ListSandboxes", "the service cannot filter instances of a single-size template")
        detail, _ = await _details(ctx, family, anchor)
        expected = detail.template
        candidates.update(family.names)
        candidates.update(p.template_id for p in expected.profiles if p.template_id is not UNSET)

    page = await ctx.native("ListSandboxes", {**options, "query": query})
    items, sources = [], {}
    for item in page.sandboxes:
        source = await _verified_source(ctx, item, expected, sources)
        if source is not None:
            item = replace(_hide_source(item), template_id=source.template_id, template_name=source.name)
        elif expected is not None:
            if item.template_id is UNSET or item.template_id in candidates:
                raise PreviewUnsupportedError("ListSandboxes", "the source of an instance cannot be verified")
            continue
        items.append(item)
    if expected is not None:
        return replace(page, sandboxes=items, max_results=query.get("maxResults", 20))
    return replace(page, sandboxes=items)


async def _sandbox(ctx, action, options):
    if action == "ListSandboxes":
        return await _list_sandboxes(ctx, options)
    if action != "CreateSandbox":
        result = await ctx.native(action, options)
        original = result if action == "GetSandbox" else result.result.sandbox
        evidence = original
        if (action == "ConnectSandbox" and looks_managed(original.template_id) and
                (original.metadata is UNSET or not _SOURCE_KEYS.issubset(original.metadata))):
            try:
                evidence = await ctx.native("GetSandbox", ctx.options() | {"path": options["path"]})
            except (CloudApiError, httpx.TransportError, CredentialException):
                return result
            if evidence.template_id != original.template_id:
                return result
        source = await _verified_source(ctx, evidence)
        if source is not None:
            projected = replace(_hide_source(original), template_id=source.template_id, template_name=source.name)
            return _with_item(result, projected)
        return result
    body = options["body"]
    service = ctx.client._current_sandboxes
    service._prepare(action, options)
    if "templateName" in body:
        name = body["templateName"]
        matches = {}
        async for page in _pages(ctx, "ListTemplates", {"maxResults": 100}):
            for row in page.templates:
                if row.template_type != "default" or (row.name != name and not _matches_logical_name(row, name)):
                    continue
                family = _marked(row)
                if family and family.names[0] != row.name:
                    continue
                if (family.name if family else row.name) == name:
                    matches[row.template_id] = family
        from ._preview_control import _physical_template_id
        candidate = _physical_template_id(set(matches))
        if matches[candidate] is None and "size" not in options:
            raw = {k: v for k, v in body.items() if k != "templateName"}
            return await ctx.native(action, {**options, "body": {**raw, "templateId": candidate}})
    elif "templateId" in body:
        candidate = body["templateId"]
        if "size" not in options and candidate == "base":
            return await ctx.native(action, options)
    else:
        return await ctx.native(action, options)
    try:
        anchor = await ctx.native("GetTemplate", ctx.options(template_id=candidate))
    except (CloudApiError, CredentialException) as exc:
        # A Team Key can launch a direct source even when the caller has no
        # separate RAM identity or template read permission. Once a marked
        # family is identified, its selection and readiness checks are required.
        no_template = isinstance(exc, CloudApiError) and exc.status_code == 404 and exc.code == "TemplateNotFound"
        no_ram = isinstance(exc, CredentialException) or isinstance(exc, CloudApiError) and exc.status_code in (401, 403)
        if ("size" not in options and "templateName" not in body
                and (no_template or (no_ram and service._key is not None))):
            return await ctx.native(action, options)
        raise
    family = _marked(anchor.template)
    raw = {k: v for k, v in options.items() if k != "size"}
    raw["body"] = {k: v for k, v in body.items() if k not in ("templateName", "templateId")}
    selection = options.get("size", (UNSET, UNSET))
    if family is None:
        if looks_managed(anchor.template.name) and "size" in options:
            raise PreviewUnsupportedError(action, "the membership of this unmarked template cannot be verified")
        raw["body"]["templateId"] = select_template(anchor.template, *selection, launching=True)
        return await ctx.native(action, raw)
    detail, members = await _details(ctx, family, anchor)
    physical = select_template(detail.template, *selection, launching=True)
    if _SOURCE_KEYS.intersection(body.get("metadata", {})):
        raise ValueError("Sandbox metadata contains a reserved template profile key")
    raw["body"]["metadata"] = {**raw["body"].get("metadata", {}), _DEFAULT: detail.template.template_id,
                               _PHYSICAL: physical, _NAME: family.name}
    raw["body"]["templateId"] = physical
    request, timeout = await ctx.prepare_launch(raw)
    try:
        result = await ctx.send_launch(raw, request, timeout)
    except Exception as exc:
        if _was_rejected(exc) or getattr(exc, "sandbox_id", None):
            raise
        raise TemplateOperationIncomplete({"operation_id": None, "token": None, "members": members},
                                          template_id=physical) from exc
    member = next(p for p in detail.template.profiles if p.template_id == physical)
    physical_name = family.names[family.sizes.index(Size(member.cpu, member.memory_size))]
    actual = result.result.sandbox.template_id
    if actual not in (physical, physical_name):
        error = CloudResponseContractError("$.templateID", result.result.api_metadata)
        raise TemplateOperationIncomplete({"operation_id": None, "token": None, "members": members},
                                          template_id=physical, sandbox_id=result.sandbox_id) from error
    _with_item(result, _hide_source(result.result.sandbox))
    return _project_instance(result, detail.template.template_id, family.name)


async def dispatch(ctx, action, options):
    if action in _preview_templates.ACTIONS:
        return await _template(ctx, action, options)
    return await _sandbox(ctx, action, options)
