"""Resource operations on the regional Team Key gateway."""

from dataclasses import dataclass
from typing import Any, Optional

import httpx

from . import _models as models
from ._common import UNSET
from ._control import CloudApiError, CloudResponseContractError, preview_model
from ._model_base import ApiMetadata
from ._transport import PreviewUnsupportedError, _path_segment


SNAPSHOTS = {"CreateSnapshot", "ListSnapshots", "DeleteSnapshot"}
CATALOGS = {"ListAvailableTemplates", "ListAvailableVolumes"}


@dataclass(frozen=True, kw_only=True)
class AvailableResourcePage:
    """A page of physical resources, using the field names sent by the gateway."""

    items: list[dict[str, Any]]
    next_token: Optional[str]
    api_metadata: ApiMetadata


def _fields(action, actual, supported):
    other = set(actual) - supported
    if other:
        raise PreviewUnsupportedError(action, "unsupported Team Key fields: " + ", ".join(sorted(other)))


def _id(value):
    if value in (".", ".."):
        raise ValueError("invalid resource ID")
    return _path_segment(value)


def request(action, path, query, body):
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
        return "POST", "/sandboxes/" + _id(body["sandboxId"]) + "/snapshots", {}, {k: v for k, v in body.items() if k == "name"}
    return "DELETE", "/templates/" + _id(path["snapshotId"]), {}, None


def _snapshot(row, meta):
    if not isinstance(row, dict) or not isinstance(row.get("snapshotID"), str) or not row["snapshotID"]:
        raise CloudResponseContractError("$.snapshotID", meta)
    return {("snapshotId" if k == "snapshotID" else k): v for k, v in row.items()}


def result(action, status, headers, payload, meta):
    token = httpx.Headers(headers).get("x-next-token")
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


def _catalog(cls, action, team, timeout, headers, query):
    options = _catalog_options(cls._client, team, timeout, headers, query)
    try:
        return cls._client._current_sandboxes.call(cls, action, options)
    except httpx.TransportError as error:
        raise CloudApiError(message="Cloud request transport failed", cause=error) from None


async def _catalog_async(cls, action, team, timeout, headers, query):
    options = _catalog_options(cls._client, team, timeout, headers, query)
    try:
        return await cls._client._current_sandboxes.call_async(cls, action, options)
    except httpx.TransportError as error:
        raise CloudApiError(message="Cloud request transport failed", cause=error) from None


class AvailableTemplates:
    @classmethod
    def list_available(cls, *, team_id: str, limit: Optional[int] = None, next_token: Optional[str] = None,
                       request_timeout: Optional[float] = None, api_headers: Optional[dict[str, str]] = None) -> AvailableResourcePage:
        return _catalog(cls, "ListAvailableTemplates", team_id, request_timeout, api_headers, _template_query(limit, next_token))


class AsyncAvailableTemplates:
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
