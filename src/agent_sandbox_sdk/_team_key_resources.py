"""Resource operations on the regional Team Key gateway."""

from dataclasses import dataclass
import time
from typing import Any, Callable, Optional

import httpx
from e2b.template.logger import LogEntry
from e2b.template.main import TemplateClass

from . import _models as models
from ._common import UNSET, UnsetType
from ._control import CloudApiError, CloudResponseContractError, preview_model
from ._recipe import FinalTemplateRecipe
from ._model_base import ApiMetadata, CloudInfo, OperationSuccessResult
from ._transport import PreviewUnsupportedError, _CredentialLookupFailed, _MissingSigningCredential, _path_segment


SNAPSHOTS = {"CreateSnapshot", "ListSnapshots", "DeleteSnapshot"}
TAG_WRITES = {"AssignTemplateTags", "RemoveTemplateTags"}
TEMPLATE_READS = {"CheckTemplateAlias", "GetTemplateTags", "GetTemplateBuildStatus", "GetTemplateUploadLink"}
CATALOGS = {"ListAvailableTemplates", "ListAvailableVolumes"}
BUILD_WRITES = {"RequestTemplateBuild", "TriggerTemplateBuild"}
GATEWAY_OPERATIONS = TEMPLATE_READS | TAG_WRITES | BUILD_WRITES | CATALOGS | SNAPSHOTS


@dataclass(frozen=True, kw_only=True)
class AvailableResourcePage:
    """A page of physical resources, using the field names sent by the gateway."""

    items: list[dict[str, Any]]
    next_token: Optional[str]
    api_metadata: ApiMetadata


@dataclass(frozen=True, kw_only=True)
class TemplateTagsResult:
    items: list[dict[str, Any]]
    api_metadata: ApiMetadata


@dataclass(frozen=True, kw_only=True)
class TemplateBuildStatusResult(CloudInfo):
    template_id: str
    build_id: str
    status: str
    logs: list[str]
    log_entries: list[dict[str, Any]]
    reason: dict[str, Any] | None | UnsetType = UNSET


@dataclass(frozen=True, kw_only=True)
class AssignedTemplateTags(CloudInfo):
    build_id: str
    tags: list[str]


@dataclass(frozen=True, kw_only=True)
class TemplateBuildResult(CloudInfo):
    template_id: str
    build_id: str
    name: str
    alias: str
    tags: list[str]
    request_metadata: ApiMetadata


def _fields(action, actual, supported):
    other = set(actual) - supported
    if other:
        raise PreviewUnsupportedError(action, "unsupported Team Key fields: " + ", ".join(sorted(other)))


def request(action, path, query, body):
    if action == "RequestTemplateBuild":
        return "POST", "/v3/templates", {}, body
    if action == "TriggerTemplateBuild":
        target = "/v2/templates/" + _path_segment(path["templateID"]) + "/builds/" + _path_segment(path["buildID"])
        return "POST", target, {}, body
    if action in TAG_WRITES:
        return ("POST" if action == "AssignTemplateTags" else "DELETE"), "/templates/tags", {}, body
    if action == "CheckTemplateAlias":
        return "GET", "/templates/aliases/" + _path_segment(path["alias"]), {}, None
    if action == "GetTemplateUploadLink":
        return "GET", "/templates/" + _path_segment(path["templateID"]) + "/files/" + _path_segment(path["hash"]), {}, None
    if action == "GetTemplateTags":
        return "GET", "/templates/" + _path_segment(path["templateID"]) + "/tags", {}, None
    if action == "GetTemplateBuildStatus":
        return "GET", "/templates/" + _path_segment(path["templateID"]) + "/builds/" + _path_segment(path["buildID"]) + "/status", query, None
    if action in CATALOGS:
        if action == "ListAvailableVolumes":
            return "GET", "/volumes", {}, None
        return "GET", "/templates", {**query, "teamID": path["teamId"]}, None
    if action == "ListSnapshots":
        aliases = {"sandboxId": "sandboxID", "name": "name", "maxResults": "limit", "nextToken": "nextToken"}
        _fields(action, query, aliases.keys())
        return "GET", "/snapshots", {aliases[k]: v for k, v in query.items() if v is not None}, None
    if action == "CreateSnapshot":
        _fields(action, body, {"sandboxId", "name"})
        return "POST", "/sandboxes/" + _path_segment(body["sandboxId"]) + "/snapshots", {}, {k: v for k, v in body.items() if k == "name"}
    return "DELETE", "/templates/" + _path_segment(path["snapshotId"]), {}, None


def _snapshot(row, meta):
    if not isinstance(row, dict) or not isinstance(row.get("snapshotID"), str) or not row["snapshotID"]:
        raise CloudResponseContractError("$.snapshotID", meta)
    normalized = dict(row)
    snapshot_id = normalized.pop("snapshotID")
    normalized["snapshotId"] = snapshot_id
    for wire_key, target_key in (
        ("teamID", "teamId"),
        ("sourceSandboxID", "sourceSandboxId"),
        ("sandboxID", "sourceSandboxId"),
        ("resourceGroupID", "resourceGroupId"),
        ("userID", "userId"),
    ):
        if wire_key in normalized:
            value = normalized.pop(wire_key)
            if value is not None and normalized.get(target_key) is None:
                normalized[target_key] = value
    return normalized


def result(action, status, headers, payload, meta):
    token = httpx.Headers(headers).get("x-next-token")
    if action in BUILD_WRITES:
        if status != 202:
            raise CloudResponseContractError("$.status", meta)
        if action == "TriggerTemplateBuild":
            return meta
        if not isinstance(payload, dict):
            raise CloudResponseContractError("$", meta)
        for key in ("templateID", "buildID"):
            if not isinstance(payload.get(key), str) or not payload[key]:
                raise CloudResponseContractError("$." + key, meta)
        if not isinstance(payload.get("tags"), list) or not all(isinstance(tag, str) for tag in payload["tags"]):
            error = CloudResponseContractError("$.tags", meta)
            error.template_id, error.build_id = payload["templateID"], payload["buildID"]
            error.request_metadata = meta
            raise error
        return TemplateBuildResult(template_id=payload["templateID"], build_id=payload["buildID"], tags=payload["tags"],
                                   name="", alias="", request_metadata=meta, api_metadata=meta,
                                   extra_fields={k: v for k, v in payload.items() if k not in ("templateID", "buildID", "tags")})
    if action == "AssignTemplateTags":
        if status != 201 or not isinstance(payload, dict):
            raise CloudResponseContractError("$.response", meta)
        build, tags = payload.get("buildID"), payload.get("tags")
        if not isinstance(build, str) or not isinstance(tags, list) or not all(isinstance(tag, str) for tag in tags):
            raise CloudResponseContractError("$.buildID/tags", meta)
        return AssignedTemplateTags(api_metadata=meta, build_id=build, tags=tags,
                                    extra_fields={k: v for k, v in payload.items() if k not in ("buildID", "tags")})
    if action == "RemoveTemplateTags":
        if status != 204:
            raise CloudResponseContractError("$.status", meta)
        return OperationSuccessResult(api_metadata=meta)
    if action in TEMPLATE_READS:
        if status not in ((200, 201) if action == "GetTemplateUploadLink" else (200,)):
            raise CloudResponseContractError("$.status", meta)
        if action == "GetTemplateUploadLink":
            if not isinstance(payload, dict) or type(payload.get("present")) is not bool:
                raise CloudResponseContractError("$.present", meta)
            if payload.get("url") is not None and not isinstance(payload["url"], str):
                raise CloudResponseContractError("$.url", meta)
            if not payload["present"] and not payload.get("url"):
                raise CloudResponseContractError("$.url", meta)
            if payload.get("headers") is not None and (not isinstance(payload["headers"], dict) or not all(
                    isinstance(value, str) for value in payload["headers"].values())):
                raise CloudResponseContractError("$.headers", meta)
            return payload
        if action == "CheckTemplateAlias":
            if not isinstance(payload, dict) or not isinstance(payload.get("templateID"), str) or not payload["templateID"]:
                raise CloudResponseContractError("$.templateID", meta)
            return True
        if action == "GetTemplateTags":
            if not isinstance(payload, list) or not all(isinstance(row, dict) and
                all(isinstance(row.get(key), str) for key in ("tag", "buildID", "createdAt")) for row in payload):
                raise CloudResponseContractError("$.tags", meta)
            return TemplateTagsResult(items=payload, api_metadata=meta)
        if not isinstance(payload, dict):
            raise CloudResponseContractError("$", meta)
        for key in ("templateID", "buildID", "status"):
            if not isinstance(payload.get(key), str) or (key != "status" and not payload[key]):
                raise CloudResponseContractError("$." + key, meta)
        for key, kind in (("logs", str), ("logEntries", dict)):
            if not isinstance(payload.get(key), list) or not all(isinstance(item, kind) for item in payload[key]):
                raise CloudResponseContractError("$." + key, meta)
        if payload.get("reason") is not None and not isinstance(payload["reason"], dict):
            raise CloudResponseContractError("$.reason", meta)
        known = {"templateID", "buildID", "status", "logs", "logEntries", "reason"}
        return TemplateBuildStatusResult(template_id=payload["templateID"], build_id=payload["buildID"], status=payload["status"],
            logs=payload["logs"], log_entries=payload["logEntries"], reason=payload.get("reason", UNSET),
            api_metadata=meta, extra_fields={k: v for k, v in payload.items() if k not in known})
    if action in CATALOGS:
        identifier = "templateID" if action == "ListAvailableTemplates" else "volumeID"
        if status != 200 or not isinstance(payload, list):
            raise CloudResponseContractError("$.items", meta)
        if any(not isinstance(row, dict) or not isinstance(row.get(identifier), str) or not row[identifier] for row in payload):
            raise CloudResponseContractError(f"$.items[].{identifier}", meta)
        return AvailableResourcePage(items=payload, next_token=token, api_metadata=meta)
    if action == "CreateSnapshot" and status in (200, 201):
        return preview_model(models.SnapshotCreateResult, {"snapshot": _snapshot(payload, meta)}, meta)
    if action == "ListSnapshots" and status == 200 and isinstance(payload, list):
        page = {"snapshots": [_snapshot(row, meta) for row in payload]}
        if token is not None:
            page["nextToken"] = token
        return preview_model(models.SnapshotPage, page, meta)
    if action == "DeleteSnapshot" and status in (200, 204) and (payload is UNSET or payload is None or isinstance(payload, dict)):
        return preview_model(models.OperationSuccessResult, payload if isinstance(payload, dict) else {}, meta)
    raise CloudResponseContractError("$.response", meta)


def _catalog_options(client, team, timeout, headers, query):
    if not isinstance(team, str) or not team.strip():
        raise ValueError("team_id must be nonempty")
    timeout, headers = client._options(timeout, headers)
    return {"path": {"teamId": team}, "query": query, "body": UNSET, "request_timeout": timeout, "headers": headers}


def _template_query(limit, token):
    if limit is not None and (not isinstance(limit, int) or isinstance(limit, bool)):
        raise TypeError("limit must be an integer")
    if token is not None and not isinstance(token, str):
        raise TypeError("next_token must be a string")
    return {name: value for name, value in (("limit", limit), ("nextToken", token)) if value is not None}


def _tag_body(field, name, tags):
    if not isinstance(name, str):
        raise TypeError("template name must be a string")
    if isinstance(tags, str):
        tags = [tags]
    if not isinstance(tags, list) or not all(isinstance(tag, str) for tag in tags):
        raise TypeError("tags must be a string or a list of strings")
    return {field: name, "tags": tags}


def _catalog(cls, action, team, timeout, headers, query, *, body=UNSET, **path):
    options = _catalog_options(cls._client, team, timeout, headers, query)
    options["path"].update(path)
    options["body"] = body
    try:
        return cls._client._current_sandboxes.call(cls, action, options)
    except httpx.TransportError as error:
        raise CloudApiError(message="Cloud request transport failed", cause=error) from None


async def _catalog_async(cls, action, team, timeout, headers, query, *, body=UNSET, **path):
    options = _catalog_options(cls._client, team, timeout, headers, query)
    options["path"].update(path)
    options["body"] = body
    try:
        return await cls._client._current_sandboxes.call_async(cls, action, options)
    except httpx.TransportError as error:
        raise CloudApiError(message="Cloud request transport failed", cause=error) from None


async def _managed_exists(cls, name, team_id, timeout, headers, deadline, *, asynchronous):
    if cls._client._use_team_key_resources:
        return False
    from ._native_profiles import _find_template
    from ._profile_operations import _Context, _DeadlineExceeded
    ctx = _Context(cls, team_id, timeout, headers, asynchronous)
    ctx.deadline = deadline
    try:
        found = await _find_template(ctx, name, managed_only=True, selecting_size=False)
    except (httpx.TransportError, _DeadlineExceeded) as exc:
        raise CloudApiError(message="Cloud request transport failed", cause=exc) from None
    except (CloudApiError, _CredentialLookupFailed, _MissingSigningCredential) as exc:
        if isinstance(exc, (_CredentialLookupFailed, _MissingSigningCredential)) or (
            not isinstance(exc, CloudResponseContractError) and exc.status_code in (400, 401, 403)
        ):
            return False
        raise
    return found is not None


def _exists_sync(cls, name, *, team_id, request_timeout, api_headers):
    start = time.monotonic()
    if _catalog(cls, "CheckTemplateAlias", team_id, request_timeout, api_headers, {}, alias=name):
        return True
    timeout, headers = cls._client._options(request_timeout, api_headers)
    deadline = start + timeout if timeout else None
    from ._profile_operations import _run_sync
    return _run_sync(_managed_exists(cls, name, team_id, timeout, headers, deadline, asynchronous=False))


async def _exists_async(cls, name, *, team_id, request_timeout, api_headers):
    start = time.monotonic()
    if await _catalog_async(cls, "CheckTemplateAlias", team_id, request_timeout, api_headers, {}, alias=name):
        return True
    timeout, headers = cls._client._options(request_timeout, api_headers)
    deadline = start + timeout if timeout else None
    return await _managed_exists(cls, name, team_id, timeout, headers, deadline, asynchronous=True)


def _build_template(cls, arguments, *, wait, asynchronous):
    from ._template_build import execute
    return execute(cls, arguments, wait=wait, asynchronous=asynchronous)


class AvailableTemplates:
    @classmethod
    def build(cls, template: FinalTemplateRecipe | TemplateClass, name: Optional[str] = None, *, team_id: str,
                    alias: Optional[str] = None, tags: Optional[list[str]] = None, cpu_count: Optional[float] = None,
                    memory_mb: Optional[int] = None, min_free_disk_mb: Optional[int] = None, skip_cache: bool = False,
                    on_build_logs: Optional[Callable[[LogEntry], None]] = None, request_timeout: Optional[float] = None,
                    api_headers: Optional[dict[str, str]] = None) -> TemplateBuildResult:
        return _build_template(cls, locals(), wait=True, asynchronous=False)

    @classmethod
    def build_in_background(cls, template: FinalTemplateRecipe | TemplateClass, name: Optional[str] = None, *, team_id: str,
                    alias: Optional[str] = None, tags: Optional[list[str]] = None, cpu_count: Optional[float] = None,
                    memory_mb: Optional[int] = None, min_free_disk_mb: Optional[int] = None, skip_cache: bool = False,
                    on_build_logs: Optional[Callable[[LogEntry], None]] = None, request_timeout: Optional[float] = None,
                    api_headers: Optional[dict[str, str]] = None) -> TemplateBuildResult:
        return _build_template(cls, locals(), wait=False, asynchronous=False)

    @classmethod
    def assign_tags(cls, target_name: str, tags: str | list[str], *, team_id: str,
                        request_timeout: Optional[float] = None, api_headers: Optional[dict[str, str]] = None) -> AssignedTemplateTags:
        body = _tag_body("target", target_name, tags)
        return _catalog(cls, "AssignTemplateTags", team_id, request_timeout, api_headers, {}, body=body)

    @classmethod
    def remove_tags(cls, name: str, tags: str | list[str], *, team_id: str,
                        request_timeout: Optional[float] = None, api_headers: Optional[dict[str, str]] = None) -> OperationSuccessResult:
        body = _tag_body("name", name, tags)
        return _catalog(cls, "RemoveTemplateTags", team_id, request_timeout, api_headers, {}, body=body)

    @classmethod
    def exists(cls, name: str, *, team_id: str,
                       request_timeout: Optional[float] = None, api_headers: Optional[dict[str, str]] = None) -> bool:
        return _exists_sync(cls, name, team_id=team_id, request_timeout=request_timeout, api_headers=api_headers)

    @classmethod
    def alias_exists(cls, alias: str, *, team_id: str,
                       request_timeout: Optional[float] = None, api_headers: Optional[dict[str, str]] = None) -> bool:
        return _exists_sync(cls, alias, team_id=team_id, request_timeout=request_timeout, api_headers=api_headers)

    @classmethod
    def get_tags(cls, template_id: str, *, team_id: str,
                       request_timeout: Optional[float] = None, api_headers: Optional[dict[str, str]] = None) -> TemplateTagsResult:
        return _catalog(cls, "GetTemplateTags", team_id, request_timeout, api_headers, {}, templateID=template_id)

    @classmethod
    def get_build_status(cls, template_id: str, build_id: str, *, team_id: str, logs_offset: Optional[int] = None,
                       request_timeout: Optional[float] = None, api_headers: Optional[dict[str, str]] = None) -> TemplateBuildStatusResult:
        if logs_offset is not None and type(logs_offset) is not int:
            raise TypeError("logs_offset must be an integer")
        query = {} if logs_offset is None else {"logsOffset": logs_offset}
        return _catalog(cls, "GetTemplateBuildStatus", team_id, request_timeout, api_headers, query, templateID=template_id, buildID=build_id)

    @classmethod
    def list_available(cls, *, team_id: str, limit: Optional[int] = None, next_token: Optional[str] = None,
                       request_timeout: Optional[float] = None, api_headers: Optional[dict[str, str]] = None) -> AvailableResourcePage:
        return _catalog(cls, "ListAvailableTemplates", team_id, request_timeout, api_headers, _template_query(limit, next_token))


class AsyncAvailableTemplates:
    @classmethod
    async def build(cls, template: FinalTemplateRecipe | TemplateClass, name: Optional[str] = None, *, team_id: str,
                    alias: Optional[str] = None, tags: Optional[list[str]] = None, cpu_count: Optional[float] = None,
                    memory_mb: Optional[int] = None, min_free_disk_mb: Optional[int] = None, skip_cache: bool = False,
                    on_build_logs: Optional[Callable[[LogEntry], None]] = None, request_timeout: Optional[float] = None,
                    api_headers: Optional[dict[str, str]] = None) -> TemplateBuildResult:
        return await _build_template(cls, locals(), wait=True, asynchronous=True)

    @classmethod
    async def build_in_background(cls, template: FinalTemplateRecipe | TemplateClass, name: Optional[str] = None, *, team_id: str,
                    alias: Optional[str] = None, tags: Optional[list[str]] = None, cpu_count: Optional[float] = None,
                    memory_mb: Optional[int] = None, min_free_disk_mb: Optional[int] = None, skip_cache: bool = False,
                    on_build_logs: Optional[Callable[[LogEntry], None]] = None, request_timeout: Optional[float] = None,
                    api_headers: Optional[dict[str, str]] = None) -> TemplateBuildResult:
        return await _build_template(cls, locals(), wait=False, asynchronous=True)

    @classmethod
    async def assign_tags(cls, target_name: str, tags: str | list[str], *, team_id: str,
                        request_timeout: Optional[float] = None, api_headers: Optional[dict[str, str]] = None) -> AssignedTemplateTags:
        body = _tag_body("target", target_name, tags)
        return await _catalog_async(cls, "AssignTemplateTags", team_id, request_timeout, api_headers, {}, body=body)

    @classmethod
    async def remove_tags(cls, name: str, tags: str | list[str], *, team_id: str,
                        request_timeout: Optional[float] = None, api_headers: Optional[dict[str, str]] = None) -> OperationSuccessResult:
        body = _tag_body("name", name, tags)
        return await _catalog_async(cls, "RemoveTemplateTags", team_id, request_timeout, api_headers, {}, body=body)

    @classmethod
    async def exists(cls, name: str, *, team_id: str,
                       request_timeout: Optional[float] = None, api_headers: Optional[dict[str, str]] = None) -> bool:
        return await _exists_async(cls, name, team_id=team_id, request_timeout=request_timeout, api_headers=api_headers)

    @classmethod
    async def alias_exists(cls, alias: str, *, team_id: str,
                       request_timeout: Optional[float] = None, api_headers: Optional[dict[str, str]] = None) -> bool:
        return await _exists_async(cls, alias, team_id=team_id, request_timeout=request_timeout, api_headers=api_headers)

    @classmethod
    async def get_tags(cls, template_id: str, *, team_id: str,
                       request_timeout: Optional[float] = None, api_headers: Optional[dict[str, str]] = None) -> TemplateTagsResult:
        return await _catalog_async(cls, "GetTemplateTags", team_id, request_timeout, api_headers, {}, templateID=template_id)

    @classmethod
    async def get_build_status(cls, template_id: str, build_id: str, *, team_id: str, logs_offset: Optional[int] = None,
                       request_timeout: Optional[float] = None, api_headers: Optional[dict[str, str]] = None) -> TemplateBuildStatusResult:
        if logs_offset is not None and type(logs_offset) is not int:
            raise TypeError("logs_offset must be an integer")
        query = {} if logs_offset is None else {"logsOffset": logs_offset}
        return await _catalog_async(cls, "GetTemplateBuildStatus", team_id, request_timeout, api_headers, query, templateID=template_id, buildID=build_id)

    @classmethod
    async def list_available(cls, *, team_id: str, limit: Optional[int] = None, next_token: Optional[str] = None,
                             request_timeout: Optional[float] = None, api_headers: Optional[dict[str, str]] = None) -> AvailableResourcePage:
        return await _catalog_async(cls, "ListAvailableTemplates", team_id, request_timeout, api_headers, _template_query(limit, next_token))


class AvailableVolumes:
    @classmethod
    def list_available(cls, *, team_id: str, request_timeout: Optional[float] = None,
                       api_headers: Optional[dict[str, str]] = None) -> AvailableResourcePage:
        return _catalog(cls, "ListAvailableVolumes", team_id, request_timeout, api_headers, {})


class AsyncAvailableVolumes:
    @classmethod
    async def list_available(cls, *, team_id: str, request_timeout: Optional[float] = None,
                             api_headers: Optional[dict[str, str]] = None) -> AvailableResourcePage:
        return await _catalog_async(cls, "ListAvailableVolumes", team_id, request_timeout, api_headers, {})
