"""Current Express Sandbox operations for the preview distribution."""
from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Union

import httpx

from ._common import UNSET, UnsetType
from ._control import CloudApiError, CloudResponseContractError, _metadata
from ._data import CurrentSandboxConnection, _header_text
from ._model_base import CloudInfo, EmptyOperationResult
from ._preview_keys import PreviewTeamKeys
from ._transport import PreviewUnsupportedError, _client_timeout, _endpoint_url, _headers, _path_segment, _result


_DOMAIN = re.compile(r"([a-z0-9-]+)\.(?:e2b\.fc|sandbox)\.aliyuncs\.com")
_ID = re.compile(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?")
_ACTIONS = {
    "createSandbox", "getSandboxV2", "deleteSandbox", "updateSandbox",
    "listSandboxesV2", "pauseSandbox", "connectSandbox",
}
_LIST_STATES = {"running", "paused", "snapshotting", "snapshot_failed", "terminated"}


@dataclass(frozen=True, kw_only=True, repr=False)
class CurrentSandboxInfo(CloudInfo):
    """Fields shared by current detail/list responses. Additional wire fields are in extra_fields."""

    sandbox_id: str
    state: str
    template_id: Union[str, UnsetType] = UNSET
    started_at: Union[str, UnsetType] = UNSET
    end_at: Union[str, UnsetType] = UNSET
    envd_version: Union[str, UnsetType] = UNSET
    metadata: Union[dict[str, str], None, UnsetType] = UNSET


@dataclass(frozen=True, kw_only=True, repr=False)
class CurrentSandboxPage(CloudInfo):
    sandboxes: list[CurrentSandboxInfo]
    next_token: Union[str, UnsetType] = UNSET


def _info(data, metadata, *, expected_id=None):
    if not isinstance(data, dict):
        raise CloudResponseContractError("$", metadata)
    values = dict(data)
    sid = values.pop("sandboxID", None)
    state = values.pop("state", None)
    if not isinstance(sid, str) or not sid or (expected_id is not None and sid != expected_id):
        raise CloudResponseContractError("$.sandboxID", metadata)
    if not isinstance(state, str) or not state:
        raise CloudResponseContractError("$.state", metadata)
    optional = {}
    for wire, name in (("templateID", "template_id"), ("startedAt", "started_at"),
                       ("endAt", "end_at"), ("envdVersion", "envd_version")):
        if wire in values:
            value = values.pop(wire)
            if not isinstance(value, str):
                raise CloudResponseContractError("$." + wire, metadata)
            optional[name] = value
    if "metadata" in values:
        tags = values.pop("metadata")
        if tags is not None and (not isinstance(tags, dict) or not all(
            isinstance(k, str) and isinstance(v, str) for k, v in tags.items()
        )):
            raise CloudResponseContractError("$.metadata", metadata)
        optional["metadata"] = tags
    return CurrentSandboxInfo(sandbox_id=sid, state=state, api_metadata=metadata, extra_fields=values, **optional)


def _only(action, values, allowed):
    unknown = sorted(set(values) - set(allowed))
    if unknown:
        raise PreviewUnsupportedError(action, "unsupported current API fields: " + ", ".join(unknown))


def _network(action, values, *, creation):
    network = dict(values)
    allowed = {"allowInternetAccess", "allowOut", "denyOut", "rules"}
    if creation:
        allowed.update(("allowPublicTraffic", "maskRequestHost"))
    _only(action, network, allowed)
    if "@fc.sandbox.identity" in network.get("rules", {}):
        raise PreviewUnsupportedError(action, "the reserved identity rule is outside the target network contract")
    for rules in network.get("rules", {}).values():
        for rule in rules:
            _only(action, rule.get("transform", {}), {"headers"})
    if "allowInternetAccess" in network:
        # The current E2B write models use snake case for this single wire field.
        network["allow_internet_access"] = network.pop("allowInternetAccess")
    return network


def _request(action, path, query, body):
    """Convert a validated target input before any key lookup or request."""
    body = {} if body is UNSET else dict(body)
    suffix = "/sandboxes"
    if "sandboxID" in path:
        sid = path["sandboxID"]
        if sid in (".", ".."):
            raise ValueError("invalid sandbox_id")
        suffix += "/" + _path_segment(sid)
    if action == "listSandboxesV2":
        _only(action, query, {"nextToken", "state", "maxResults"})
        names = {"maxResults": "limit"}
        params = {names.get(k, k): v for k, v in query.items()}
        if "state" in params:
            if not params["state"] or not set(params["state"]).issubset(_LIST_STATES):
                raise PreviewUnsupportedError(action, "the current state filter accepts the five E2B list states")
            params["state"] = ",".join(params["state"])
        return "GET", "/v2/sandboxes", params, None
    if action == "createSandbox":
        _only(action, body, {"templateID", "timeout", "metadata", "envVars", "network"})
        if not body.get("templateID"):
            raise PreviewUnsupportedError(action, "the current create operation requires template_id")
        if any(k.startswith("fc.sandbox.") or k == "layerTemplateMounts" for k in body.get("metadata", {})):
            raise PreviewUnsupportedError(action, "metadata cannot carry reserved Sandbox configuration")
        body["secure"] = True
        if "network" in body:
            network = _network(action, body["network"], creation=True)
            if "allow_internet_access" in network:
                body["allow_internet_access"] = network.pop("allow_internet_access")
            body["network"] = network
        return "POST", suffix, {}, body
    if action == "getSandboxV2":
        return "GET", suffix, {}, None
    if action == "deleteSandbox":
        return "DELETE", suffix, {}, None
    if action in ("pauseSandbox", "connectSandbox") and body.get("memory") is False:
        raise PreviewUnsupportedError(action, "the current Express service does not support filesystem-only pause or resume")
    if action == "pauseSandbox":
        return "POST", suffix + "/pause", {}, body
    if action == "connectSandbox":
        return "POST", suffix + "/connect", {}, {"timeout": 300, **body}
    if set(body) == {"timeout"}:
        return "POST", suffix + "/timeout", {}, body
    if set(body) == {"network"}:
        return "PUT", suffix + "/network", {}, _network(action, body["network"], creation=False)
    raise PreviewUnsupportedError(action, "use one timeout or one current network update per call")


class CurrentSandboxApi:
    def __init__(self, owner, pop_endpoint, endpoint, api_key, team_id, create_if_missing):
        cloud = _endpoint_url(pop_endpoint)
        match = re.fullmatch(r"sandbox\.([a-z0-9-]+)\.aliyuncs\.com", cloud.host)
        if endpoint is None and match and cloud.scheme == "https" and cloud.port is None:
            endpoint = f"https://api.{match[1]}.e2b.fc.aliyuncs.com"
        self.endpoint = _endpoint_url(endpoint) if endpoint is not None else None
        self._region = None
        if self.endpoint is not None and self.endpoint.scheme == "https" and self.endpoint.port is None:
            if self.endpoint.host.startswith("api."):
                identified = _DOMAIN.fullmatch(self.endpoint.host.removeprefix("api."))
                self._region = identified[1] if identified else None
        if match and self._region is not None and match[1] != self._region:
            raise ValueError("official POP and Sandbox endpoints must use the same region")
        if (api_key is None) != (team_id is None):
            raise ValueError("api_key and api_key_team_id must be configured together")
        if api_key is not None and (not _header_text(api_key) or not isinstance(team_id, str) or not team_id.strip()):
            raise ValueError("invalid preview API key or Team binding")
        if not isinstance(create_if_missing, bool) or (create_if_missing and api_key is not None):
            raise ValueError("create_api_key_if_missing requires automatic Team key selection")
        if self.endpoint is None and (api_key is not None or create_if_missing):
            raise ValueError("an explicit sandbox_endpoint is required with a custom POP endpoint")
        self._key = api_key
        self._team_id = team_id
        self._keys = PreviewTeamKeys(owner, create_if_missing=create_if_missing)

    def handles(self, action):
        return self.endpoint is not None and action in _ACTIONS

    def _prepare(self, action, options):
        team = options["path"]["teamID"]
        if self._key is not None and team != self._team_id:
            raise ValueError("team_id differs from the configured api_key_team_id")
        method, path, query, body = _request(action, options["path"], options["query"], options["body"])
        headers = _headers(options["headers"])
        if any(k.startswith(("x-acs-", "e2b-")) for k in headers):
            raise ValueError("POP and E2B credential or routing headers cannot be set on current Sandbox calls")
        timeout = _client_timeout(options["request_timeout"])
        return team, httpx.Request(method, self.endpoint.join(path), params=query, json=body, headers=headers), timeout

    def call(self, cls, action, options):
        team, request, timeout = self._prepare(action, options)
        request.headers["X-API-Key"] = self._key or self._keys.get(team, request_timeout=options["request_timeout"])
        with httpx.Client(timeout=timeout, follow_redirects=False) as client:
            response = client.send(request)
        return self._finish(cls, action, options["path"], response)

    async def call_async(self, cls, action, options):
        team, request, timeout = self._prepare(action, options)
        request.headers["X-API-Key"] = self._key or await self._keys.get_async(team, request_timeout=options["request_timeout"])
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
            response = await client.send(request)
        return self._finish(cls, action, options["path"], response)

    def _finish(self, cls, action, path, response):
        status, headers, payload = _result(response)
        meta = _metadata(status, headers, payload)
        if not 200 <= status < 300:
            error = payload if isinstance(payload, dict) else {}
            raise CloudApiError(status_code=status, code=error.get("code", UNSET),
                                message=error.get("message", ""), request_id=meta.request_id, headers=headers)
        if action in ("createSandbox", "connectSandbox"):
            accepted = (201,) if action == "createSandbox" else (200, 201)
            if status not in accepted:
                raise CloudResponseContractError("$.status", meta)
            sid = payload.get("sandboxID") if isinstance(payload, dict) else None
            if not isinstance(sid, str) or not _ID.fullmatch(sid) or sid != path.get("sandboxID", sid):
                raise CloudResponseContractError("$.sandboxID", meta)
            try:
                connection = CurrentSandboxConnection.from_response(payload)
                domain = connection.domain
                origin = None
                # Only an official regional control origin may establish this implicit instance route.
                issued = _DOMAIN.fullmatch(domain)
                if issued and issued[1] == self._region:
                    origin = f"https://49983-{sid}.{domain}"
                instance = cls.__new__(cls)
                instance._bind_data(connection, envd_url=origin, envd_direct_url=origin)
                instance._control_team_id = path["teamID"]
            except (ValueError, TypeError):
                error = CloudResponseContractError("$.connection", meta)
                error.sandbox_id = sid  # A successful write can require cleanup even with a malformed binding.
                raise error from None
            return instance
        if action in ("getSandboxV2", "listSandboxesV2"):
            if status != 200:
                raise CloudResponseContractError("$.status", meta)
            if action == "getSandboxV2":
                return _info(payload, meta, expected_id=path["sandboxID"])
            if not isinstance(payload, list):
                raise CloudResponseContractError("$", meta)
            return CurrentSandboxPage(sandboxes=[_info(row, meta) for row in payload], api_metadata=meta,
                                      next_token=response.headers.get("x-next-token", UNSET))
        if status != 204 or payload is not UNSET:
            raise CloudResponseContractError("$.status" if status != 204 else "$", meta)
        return EmptyOperationResult(api_metadata=meta)
