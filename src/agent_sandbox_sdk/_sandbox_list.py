"""Regional POP filtering by template name and resource tag, with verified multi-size membership."""
from __future__ import annotations

from dataclasses import replace
from types import MappingProxyType

import httpx

from . import _models as models
from ._common import UNSET
from ._control import CloudApiError, CloudResponseContractError, _arguments, _metadata, preview_model
from ._native_profiles import _list_sandboxes, _marked, _matches_logical_name, _pages, _sandbox_sources
from ._preview_templates import _tags
from ._profile_operations import _Context, _run_sync
from ._template_cursor import _TOKEN_PREFIX, _cursor, _read_cursor
from ._transport import PreviewUnsupportedError


async def _find_template(ctx, name, *, managed_only):
    matches = set()
    prefixes = ["abx_" + name + "_"] if managed_only else [name, "abx_" + name + "_"]
    for prefix in prefixes:
        async for page in _pages(ctx, {"prefix": prefix, "maxResults": 100}):
            for item in page.templates:
                if item.template_type == "layer":
                    continue
                if item.name == name and not managed_only and _marked(item) is None:
                    matches.add(item.template_id)
                elif _matches_logical_name(item, name) and item.name.endswith("_d"):
                    family = _marked(item)
                    if family and family.name == name and item.name == family.names[0]:
                        matches.add(item.template_id)
                if len(matches) > 1:
                    raise ValueError("template_name matches multiple templates in the specified Team")
    return next(iter(matches), None)


def _pop_page(response, team, exact_name, exact_id=None):
    status, headers, payload = response
    meta = _metadata(status, headers, payload)
    obj = payload if isinstance(payload, dict) else {}
    code = obj.get("code", obj.get("Code", UNSET))
    http_status = obj.get("httpStatusCode")
    if not 200 <= status < 300 or obj.get("success") is False or (
        type(http_status) is int and http_status >= 400
    ) or (code not in (UNSET, "", 200, "200", "OK", "Success")):
        raise CloudApiError(status_code=status, code=code, message=obj.get("message", obj.get("Message", "")),
                            request_id=meta.request_id, headers=headers, details=obj.get("details", obj.get("Details", UNSET)),
                            access_denied_detail=obj.get("accessDeniedDetail", obj.get("AccessDeniedDetail", UNSET)))
    rows = obj.get("sandboxes")
    if status != 200 or not isinstance(rows, list):
        raise CloudResponseContractError("$.sandboxes", meta)
    extras = {k: v for k, v in obj.items() if k not in ("code", "message", "requestId", "sandboxes", "nextToken", "maxResults")}
    data = {k: obj[k] for k in ("code", "message", "requestId", "nextToken", "maxResults") if k in obj}
    if type(code) is int:
        extras["code"] = code
        data["code"] = str(code)
    meta = replace(meta, envelope_fields=MappingProxyType(extras))
    common = {"sandboxID": "sandboxId", "templateID": "templateId", "teamID": "teamId",
              "snapshotID": "snapshotId", "domain": "sandboxDomain"}
    fields = models._WIRE_FIELDS["SandboxInfo"]
    normalized, other = [], []
    for index, row in enumerate(rows):
        path = f"$.sandboxes[{index}]"
        if not isinstance(row, dict) or row.get("teamID") != team:
            raise CloudResponseContractError(path + ".teamID", meta)
        if not isinstance(row.get("sandboxID"), str) or not row["sandboxID"]:
            raise CloudResponseContractError(path + ".sandboxID", meta)
        if exact_name is not None and row.get("templateName") != exact_name:
            raise CloudResponseContractError(path + ".templateName", meta)
        if exact_id is not None and row.get("templateID") != exact_id:
            raise CloudResponseContractError(path + ".templateID", meta)
        record = {common.get(k, k): v for k, v in row.items() if common.get(k, k) in fields}
        network = record.get("network")
        if isinstance(network, dict) and isinstance(network.get("egressProxy"), dict):
            record["network"] = {**network, "egressProxy": {k: v for k, v in network["egressProxy"].items()
                                                           if k in ("address", "username")}}
        normalized.append(record)
        other.append({k: v for k, v in row.items() if common.get(k, k) not in fields})
    result = preview_model(models.SandboxPage, {**data, "sandboxes": normalized}, meta)
    return replace(result, sandboxes=[replace(item, extra_fields=extra) for item, extra in zip(result.sandboxes, other)])


async def _pop(ctx, query, name=UNSET, *, template_id=None):
    params = {"teamID": ctx.team, "maxResults": query.get("maxResults", 20),
              "state": ",".join(query.get("state") or ("running", "paused"))}
    params.update({key: query[key] for key in ("order", "startedAfter") if key in query})
    if template_id is not None:
        params["templateID"] = template_id
    if name is not UNSET:
        params["templateName"] = name
    if query.get("nextToken"):
        params["nextToken"] = query["nextToken"]
    if "resourceTags" in query:
        params["resourceTags"] = _tags(query["resourceTags"])
    args = ctx.remaining({"path": {}, "query": params, "body": UNSET,
                          "headers": ctx.headers, "request_timeout": ctx.timeout})
    try:
        if ctx.asynchronous:
            response = await ctx.client._transport.request_async("ListSandboxes", **args)
        else:
            response = ctx.client._transport.request("ListSandboxes", **args)
    except httpx.TransportError as exc:
        raise CloudApiError(message="Cloud request transport failed", cause=exc) from None
    return _pop_page(response, ctx.team, None if name is UNSET else name, template_id)


class PreviewSandboxList:
    def __init__(self, cls, filters, asynchronous):
        self.cls = cls
        self.asynchronous = asynchronous
        self.name = filters["template_name"]
        if self.name is not UNSET:
            if not isinstance(self.name, str) or not self.name:
                raise ValueError("template_name must be a nonempty string")
            if filters["template_id"] is not UNSET:
                raise ValueError("supply only one of template_name and template_id")
        metadata = filters["metadata"]
        self.gateway = metadata is not UNSET and bool(metadata)
        tags = filters["resource_tags"]
        if self.gateway and tags is not UNSET and tags:
            raise PreviewUnsupportedError("ListSandboxes", "metadata and resource_tags cannot be combined")
        self.physical_filter = filters["template_id"] is not UNSET and not (tags is not UNSET and tags)
        self.historical_id = None
        self.direct = False
        self.source = None

    def read(self, values):
        task = self._page(values)
        return task if self.asynchronous else _run_sync(task)

    async def _page(self, values):
        client = self.cls._client
        team = values["team_id"]
        options = _arguments(client, "ListSandboxes", values)
        ctx = _Context(self.cls, team, options["request_timeout"], options["headers"], self.asynchronous)
        query = dict(options["query"])
        token = query.get("nextToken")
        mode = "gateway" if self.gateway else "pop"
        anchor = query.pop("templateId", None)
        if isinstance(token, str) and token.startswith(_TOKEN_PREFIX):
            anchor, query["nextToken"] = _read_cursor(token, team, self.name, mode)
        if self.historical_id is not None:
            return await _pop(ctx, query, template_id=self.historical_id)
        if self.gateway:
            client._current_sandboxes._prepare("ListSandboxes", {**options, "query": query})
            if self.source is None and anchor is None:
                anchor = await _find_template(ctx, self.name, managed_only=False)
                if anchor is None:
                    raise ValueError("template_name did not match a visible template in the specified Team")
        elif self.source is None and anchor is None:
            page = await _pop(ctx, query, self.name)
            if self.direct or self.name is UNSET or token or page.sandboxes or page.next_token not in (UNSET, None, ""):
                self.direct = True
                return page
            try:
                anchor = await _find_template(ctx, self.name, managed_only=True)
            except CloudApiError as exc:
                if exc.status_code not in (401, 403):
                    raise
                anchor = None
            if anchor is None:
                self.direct = True
                return page

        if self.source is None:
            self.source = await _sandbox_sources(ctx, anchor, allow_missing=not self.gateway and self.name is UNSET)
            if self.source is None:
                self.historical_id = anchor
                return await _pop(ctx, query, template_id=anchor)
            if self.name is not UNSET and self.source[1] != self.name:
                self.source = None
                raise ValueError("next_token no longer identifies the requested template")
        default, public_name, members = self.source
        if self.gateway or self.physical_filter:
            page = await _list_sandboxes(ctx, {**options, "query": {**query, "templateId": default}}, source=self.source)
        else:
            page = await _pop(ctx, query, UNSET)
            names = set(members.values()) | {public_name}
            selected = []
            for index, item in enumerate(page.sandboxes):
                if item.snapshot_id not in (UNSET, None, ""):
                    continue
                if item.template_id in members:
                    selected.append(replace(item, template_id=default, template_name=public_name))
                elif item.template_name in names and (not isinstance(item.template_id, str) or not item.template_id):
                    raise CloudResponseContractError(f"$.sandboxes[{index}].templateID", page.api_metadata)
            page = replace(page, sandboxes=selected)
        if self.name is not UNSET and isinstance(page.next_token, str) and page.next_token:
            page = replace(page, next_token=_cursor(team, self.name, default, mode, page.next_token))
        return page
