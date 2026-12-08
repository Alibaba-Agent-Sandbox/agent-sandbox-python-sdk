"""Current Express Sandbox operations for the preview distribution."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
import json
import re
from uuid import UUID

import httpx

from . import _models as models
from ._common import UNSET
from ._control import CloudApiError, CloudResponseContractError, _metadata, _snake, preview_model
from ._data import _header_text
from ._preview_keys import PreviewTeamKeys
from ._template_sizes import looks_managed, select_template
from ._transport import PreviewUnsupportedError, _client_timeout, _endpoint_url, _headers, _path_segment, _result


_DOMAIN = re.compile(r"([a-z0-9-]+)\.(?:e2b\.fc|sandbox)\.aliyuncs\.com")
_ID = re.compile(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?")
_ACTIONS = {
    "CreateSandbox", "GetSandbox", "DeleteSandbox", "UpdateSandbox",
    "ListSandboxes", "PauseSandbox", "ConnectSandbox", "AllocateSandboxL4Endpoint",
}
_LIST_STATES = ("running", "paused", "snapshotting", "snapshot_failed", "terminated")


def _sandbox_fields(data, meta, *, expected_id, team, connection=False):
    """Translate fields from this receipt. Team routing and method arguments are separate."""
    if not isinstance(data, dict):
        raise CloudResponseContractError("$", meta)
    sid = data.get("sandboxID")
    if not isinstance(sid, str) or not _ID.fullmatch(sid) or (expected_id is not None and sid != expected_id):
        raise CloudResponseContractError("$.sandboxID", meta)
    result = {"sandboxId": sid}
    for spelling in ("teamID", "teamId"):
        if data.get(spelling) is not None:
            if data[spelling] != team:
                raise CloudResponseContractError("$." + spelling, meta)
            result["teamId"] = data[spelling]
    if not connection and (not isinstance(data.get("state"), str) or not data["state"]):
        raise CloudResponseContractError("$.state", meta)
    for name in ("state", "startedAt", "endAt"):
        if data.get(name) is not None:
            result[name] = data[name]
    template = data.get("templateID")
    if isinstance(template, str):
        result["templateId"] = template
    elif not connection and template is not None:
        raise CloudResponseContractError("$.templateID", meta)

    metadata = data.get("metadata")
    if metadata is not None:
        if not isinstance(metadata, dict):
            raise CloudResponseContractError("$.metadata", meta)
        result["metadata"] = {key: value for key, value in metadata.items()
                              if not key.startswith("fc.sandbox.") and key != "layerTemplateMounts"}

    if data.get("cpuCount") is not None:
        if type(data["cpuCount"]) is not int:
            raise CloudResponseContractError("$.cpuCount", meta)
        result["cpu"] = data["cpuCount"]
    for old, new in (("memoryMB", "memorySize"), ("diskSizeMB", "diskSize")):
        if data.get(old) is None:
            continue
        mib = data[old]
        if type(mib) is not int or mib < 0:
            raise CloudResponseContractError("$." + old, meta)
        # E2B declares MiB, while the public model accepts integral MB only.
        megabytes, remainder = divmod(mib * 1_048_576, 1_000_000)
        if not remainder and megabytes < 2**31:
            result[new] = megabytes

    network = data.get("network")
    if network is not None and not isinstance(network, dict):
        raise CloudResponseContractError("$.network", meta)
    values = {key: value for key, value in (network or {}).items()
              if key in {"allowPublicTraffic", "maskRequestHost", "allowOut", "denyOut"} and value is not None}
    if data.get("allowInternetAccess") is not None:
        values["allowInternetAccess"] = data["allowInternetAccess"]
    if values:
        result["network"] = values
    lifecycle = data.get("lifecycle")
    if lifecycle is not None:
        if not isinstance(lifecycle, dict):
            raise CloudResponseContractError("$.lifecycle", meta)
        for key in ("onTimeout", "autoResume"):
            if lifecycle.get(key) is not None:
                result[key] = lifecycle[key]
    if connection:
        for old, new in (("domain", "domain"), ("envdAccessToken", "accessToken")):
            if not _header_text(data.get(old)):
                raise CloudResponseContractError("$." + old, meta)
            result[new] = data[old]
        if data.get("trafficAccessToken") is not None:
            result["trafficAccessToken"] = data["trafficAccessToken"]
    return result


def _receipt_fields(data):
    # Preserve useful old units and runtime metadata without exposing raw credentials or header rules.
    return {key: data[key] for key in ("clientID", "alias", "envdVersion", "memoryMB", "diskSizeMB")
            if key in data and type(data[key]) in (str, int, type(None))}


def _only(action, values, allowed):
    unknown = sorted(set(values) - set(allowed))
    if unknown:
        raise PreviewUnsupportedError(action, "unsupported current API fields: " + ", ".join(_snake(key) for key in unknown))


def _create_source(body):
    # The current gateway interprets a qualified name solely as a snapshot.
    # A missing UUID, however, falls back to a template with the same name.
    if "snapshotId" in body:
        raise PreviewUnsupportedError("CreateSandbox", "use a qualified snapshot_name for unambiguous snapshot recovery")
    if "snapshotName" in body:
        name = body.pop("snapshotName")
        if not re.fullmatch(r"[^/:]+/[_A-Za-z][-_A-Za-z0-9]{0,63}(?::[_A-Za-z][-_A-Za-z0-9]{0,63})?", name):
            raise ValueError("snapshot_name must be a qualified Team/name or Team/name:tag")
        forbidden = body.keys() & {"envVars", "volumeMounts", "ingressVpcConfig", "egressVpcConfig", "iam"}
        if forbidden:
            raise PreviewUnsupportedError("CreateSandbox", "snapshot recovery does not accept " +
                                          ", ".join(sorted(_snake(key) for key in forbidden)))
        return name
    if "templateName" in body:
        name = body.pop("templateName")
        if "/" in name:
            raise ValueError("template_name cannot contain '/'")
        # Resolved from the Team's canonical template records before submission.
        return None
    return _template_source(body.pop("templateId"))


def _template_source(template_id):
    if "/" in template_id:
        raise ValueError("use snapshot_name for a qualified snapshot reference")
    try:
        UUID(template_id)
    except ValueError:
        return template_id
    raise PreviewUnsupportedError("CreateSandbox", "the current gateway can interpret this template_id as a snapshot")


def _matching_templates(rows, name):
    return {row.template_id for row in rows if row.name == name and row.template_type == "default"}


def _physical_template_id(matches):
    if len(matches) != 1:
        raise ValueError("template_name must match exactly one ordinary second-generation template in the specified Team")
    template_id, = matches
    return _template_source(template_id)


def _create_body(body):
    action = "CreateSandbox"
    _only(action, body, {"templateId", "templateName", "snapshotName", "snapshotId", "timeout", "onTimeout",
                         "autoResume", "metadata", "envVars", "network", "volumeMounts", "iam",
                         "sandboxId", "ingressVpcConfig", "egressVpcConfig"})
    body["templateID"] = _create_source(body)
    body["secure"] = True
    if "onTimeout" in body:
        on_timeout = body.pop("onTimeout")
        if on_timeout == "pause_filesystem":
            raise PreviewUnsupportedError(action, "the current service supports full-memory pause only")
        body["autoPause"] = on_timeout == "pause"
    if "autoResume" in body:
        if body["autoResume"] and not body.get("autoPause"):
            raise PreviewUnsupportedError(action, "auto_resume=True requires on_timeout='pause' on this service")
        body["autoResume"] = {"enabled": body["autoResume"]}

    metadata = dict(body.get("metadata", {}))
    if any(k.startswith("fc.sandbox.") or k == "layerTemplateMounts" for k in metadata):
        raise PreviewUnsupportedError(action, "metadata cannot carry reserved Sandbox configuration")
    for field, key in (("ingressVpcConfig", "portforwardvpc"), ("egressVpcConfig", "vpc")):
        if field in body:
            metadata["fc.sandbox.network." + key] = json.dumps(body.pop(field), separators=(",", ":"))
    if "sandboxId" in body:
        metadata["fc.sandbox.id"] = body.pop("sandboxId")
    if "iam" in body:
        identity = body.pop("iam").get("managedIdentity", {})
        _only(action, identity, {"name", "sessionPolicy", "roleDomains", "failStrategy"})
        for field, suffix in (("name", "name"), ("sessionPolicy", "role.policy"),
                              ("roleDomains", "role.domains"), ("failStrategy", "role.failStrategy")):
            if field in identity:
                value = identity[field]
                metadata["fc.sandbox.identity." + suffix] = (json.dumps(value, separators=(",", ":"))
                                                             if field in {"sessionPolicy", "roleDomains"} else value)
    if metadata:
        body["metadata"] = metadata
    if "network" in body:
        network = _network(action, body["network"], creation=True)
        if "allow_internet_access" in network:
            body["allow_internet_access"] = network.pop("allow_internet_access")
        body["network"] = network
    return body


def _network(action, values, *, creation):
    network = deepcopy(values)
    allowed = {"allowInternetAccess", "allowOut", "denyOut", "rules"}
    if creation:
        allowed.update(("allowPublicTraffic", "maskRequestHost"))
    _only(action, network, allowed)
    for host, rules in network.get("rules", {}).items():
        if host.lower() == "@fc.sandbox.identity":
            raise ValueError("the @fc.sandbox.identity network rule is reserved")
        for rule in rules:
            transform = rule.get("transform", {})
            headers = transform.get("headers", {})
            if any(key.lower().startswith("fc.sandbox.") for key in headers):
                raise ValueError("network transform headers cannot contain reserved service configuration")
            if "headerValueReplacements" in transform:
                headers["fc.sandbox.network.header-value-replacements"] = json.dumps(
                    transform.pop("headerValueReplacements"), separators=(",", ":"))
            if "tlsSkipVerify" in transform:
                if not re.fullmatch(r"[^:/]+:[0-9]+", host) or not 1 <= int(host.rsplit(":", 1)[1]) <= 65535:
                    raise ValueError("tls_skip_verify requires an explicit HTTPS destination port")
                headers["fc.sandbox.network.tls-skip-verify"] = "true" if transform.pop("tlsSkipVerify") else "false"
            if headers:
                transform["headers"] = headers
    if "allowInternetAccess" in network:
        # The current E2B write models use snake case for this single wire field.
        network["allow_internet_access"] = network.pop("allowInternetAccess")
    return network


def _request(action, path, query, body):
    """Convert a validated target input before any key lookup or request."""
    body = {} if body is UNSET else dict(body)
    if "timeout" in body:
        if action == "CreateSandbox" and body["timeout"] == 0:
            del body["timeout"]  # Zero selects the same service default as omission.
        else:
            body["timeout"] = max(60, body["timeout"])
    suffix = "/sandboxes"
    if "sandboxId" in path:
        sid = path["sandboxId"]
        if sid in (".", ".."):
            raise ValueError("invalid sandbox_id")
        suffix += "/" + _path_segment(sid)
    if action == "ListSandboxes":
        _only(action, query, {"nextToken", "state", "maxResults"})
        states = query.get("state", _LIST_STATES)
        if not states or not set(states).issubset(_LIST_STATES):
            raise PreviewUnsupportedError(action, "the current state filter accepts the five E2B list states")
        params = {"limit": query.get("maxResults", 20), "state": ",".join(states)}
        if query.get("nextToken") is not None:
            params["nextToken"] = query["nextToken"]
        return "GET", "/v2/sandboxes", params, None
    if action == "CreateSandbox":
        return "POST", suffix, {}, _create_body(body)
    if action == "AllocateSandboxL4Endpoint":
        body["protocol"] = body.get("protocol", "tcp").lower()
        return "POST", suffix + "/fc-l4-ip", {}, body
    if action == "GetSandbox":
        return "GET", suffix, {}, None
    if action == "DeleteSandbox":
        return "DELETE", suffix, {}, None
    if action in ("PauseSandbox", "ConnectSandbox") and body.get("memory") is False:
        raise PreviewUnsupportedError(action, "the current Express service does not support filesystem-only pause or resume")
    if action == "PauseSandbox":
        return "POST", suffix + "/pause", {}, body
    if action == "ConnectSandbox":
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
        return action in _ACTIONS

    def _prepare(self, action, options):
        if self.endpoint is None:
            raise PreviewUnsupportedError(action, "set sandbox_endpoint for the current Team-key service with a custom POP origin")
        team = options["path"]["teamId"]
        if self._key is not None and team != self._team_id:
            raise ValueError("team_id differs from the configured api_key_team_id")
        method, path, query, body = _request(action, options["path"], options["query"], options["body"])
        headers = _headers(options["headers"])
        if any(k.startswith(("x-acs-", "e2b-")) for k in headers):
            raise ValueError("POP and E2B credential or routing headers cannot be set on current Sandbox calls")
        timeout = _client_timeout(options["request_timeout"])
        return team, dict(method=method, url=self.endpoint.join(path), params=query, json=body, headers=headers), timeout

    def call(self, cls, action, options):
        team, request, timeout = self._prepare(action, options)
        if action == "CreateSandbox" and "templateName" in options["body"]:
            pages = cls._client.Template.list(team_id=team, max_results=100, request_timeout=options["request_timeout"])
            matches = set()
            while pages.has_next:
                matches.update(_matching_templates(pages.next_items(), options["body"]["templateName"]))
            request["json"]["templateID"] = _physical_template_id(matches)
        if "size" in options:
            item = cls._client.Template.get_info(
                request["json"]["templateID"], team_id=team, request_timeout=options["request_timeout"])
            if looks_managed(item.template.name) and cls._client._profile_store is None:
                raise PreviewUnsupportedError(action, "the size of this unmarked template cannot be verified")
            if item.template.profiles is not UNSET:
                raise ValueError("template ownership changed during size selection; look up the original ID again")
            request["json"]["templateID"] = _template_source(select_template(
                item.template, *options["size"], launching=True))
        request["headers"]["X-API-Key"] = self._key or self._keys.get(team, request_timeout=options["request_timeout"])
        return self.send_prepared(cls, action, options, request, timeout)

    def send_prepared(self, cls, action, options, request, timeout):
        with httpx.Client(timeout=timeout, follow_redirects=False) as client:
            response = client.send(httpx.Request(**request))
        return self._finish(cls, action, options, response)

    async def call_async(self, cls, action, options):
        team, request, timeout = self._prepare(action, options)
        if action == "CreateSandbox" and "templateName" in options["body"]:
            pages = cls._client.AsyncTemplate.list(team_id=team, max_results=100, request_timeout=options["request_timeout"])
            matches = set()
            while pages.has_next:
                matches.update(_matching_templates(await pages.next_items(), options["body"]["templateName"]))
            request["json"]["templateID"] = _physical_template_id(matches)
        if "size" in options:
            item = await cls._client.AsyncTemplate.get_info(
                request["json"]["templateID"], team_id=team, request_timeout=options["request_timeout"])
            if looks_managed(item.template.name) and cls._client._profile_store is None:
                raise PreviewUnsupportedError(action, "the size of this unmarked template cannot be verified")
            if item.template.profiles is not UNSET:
                raise ValueError("template ownership changed during size selection; look up the original ID again")
            request["json"]["templateID"] = _template_source(select_template(
                item.template, *options["size"], launching=True))
        request["headers"]["X-API-Key"] = self._key or await self._keys.get_async(team, request_timeout=options["request_timeout"])
        return await self.send_prepared_async(cls, action, options, request, timeout)

    async def send_prepared_async(self, cls, action, options, request, timeout):
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
            response = await client.send(httpx.Request(**request))
        return self._finish(cls, action, options, response)

    def _finish(self, cls, action, options, response):
        path = options["path"]
        status, headers, payload = _result(response)
        meta = _metadata(status, headers, payload)
        if not 200 <= status < 300:
            error = payload if isinstance(payload, dict) else {}
            raise CloudApiError(status_code=status, code=error.get("code", UNSET),
                                message=error.get("message", ""), request_id=meta.request_id, headers=headers)
        if action in ("CreateSandbox", "ConnectSandbox"):
            if status not in (200, 201):
                raise CloudResponseContractError("$.status", meta)
            sid = payload.get("sandboxID") if isinstance(payload, dict) else None
            try:
                requested_id = options["body"].get("sandboxId") if action == "CreateSandbox" else path["sandboxId"]
                fields = _sandbox_fields(payload, meta, expected_id=requested_id,
                                         team=path["teamId"], connection=True)
                version = payload.get("envdVersion")
                if not _header_text(version):
                    raise CloudResponseContractError("$.envdVersion", meta)
                receipt = {"sandbox": fields}
                for name in ("code", "message"):
                    if isinstance(payload.get(name), str):
                        receipt[name] = payload[name]
                result = preview_model(models.SandboxConnectionResult, receipt, meta)
                result = replace(result, sandbox=replace(result.sandbox, extra_fields=_receipt_fields(payload)))
                origin = None
                issued = _DOMAIN.fullmatch(result.sandbox.domain)
                if issued and issued[1] == self._region:
                    origin = f"https://49983-{sid}.{result.sandbox.domain}"
                return cls._from_control_result(
                    result, team_id=path["teamId"], sandbox_id=path.get("sandboxId"),
                    connection_data={"envd_version": version, "envd_url": origin, "envd_direct_url": origin},
                )
            except (CloudResponseContractError, ValueError, TypeError) as cause:
                error = cause if isinstance(cause, CloudResponseContractError) else CloudResponseContractError("$.connection", meta)
                if (action == "CreateSandbox" and isinstance(sid, str) and _ID.fullmatch(sid)
                        and options["body"].get("sandboxId", sid) == sid
                        and all(payload.get(key) in (None, path["teamId"]) for key in ("teamID", "teamId"))):
                    # Never identify another Team's resource as a cleanup candidate.
                    error.sandbox_id = sid
                    if isinstance(payload.get("templateID"), str):
                        error.template_id = payload["templateID"]
                raise error from None
        if action == "AllocateSandboxL4Endpoint":
            if status != 200:
                raise CloudResponseContractError("$.status", meta)
            if not isinstance(payload, dict) or not _header_text(payload.get("host")):
                raise CloudResponseContractError("$.host", meta)
            port = payload.get("port")
            if type(port) is not int or not 1 <= port <= 65535:
                raise CloudResponseContractError("$.port", meta)
            if type(payload.get("internalPort")) is not int or payload["internalPort"] != options["body"]["internalPort"]:
                raise CloudResponseContractError("$.internalPort", meta)
            if payload.get("protocol") != "tcp":
                raise CloudResponseContractError("$.protocol", meta)
            return models.L4EndpointInfo(api_metadata=meta, host=payload["host"], port=port,
                                         internal_port=payload["internalPort"], protocol=payload["protocol"])
        if action in ("GetSandbox", "ListSandboxes"):
            if status != 200:
                raise CloudResponseContractError("$.status", meta)
            if action == "GetSandbox":
                fields = _sandbox_fields(payload, meta, expected_id=path["sandboxId"], team=path["teamId"])
                return replace(preview_model(models.SandboxInfo, fields, meta), extra_fields=_receipt_fields(payload))
            if not isinstance(payload, list):
                raise CloudResponseContractError("$", meta)
            page = {"sandboxes": [
                _sandbox_fields(row, meta, expected_id=None, team=path["teamId"]) for row in payload
            ]}
            if response.headers.get("x-next-token"):
                page["nextToken"] = response.headers["x-next-token"]
            result = preview_model(models.SandboxPage, page, meta)
            return replace(result, sandboxes=[
                replace(item, extra_fields=_receipt_fields(row)) for item, row in zip(result.sandboxes, payload)
            ])
        if action in ("PauseSandbox", "DeleteSandbox"):
            if status == 204 and payload is UNSET:
                return preview_model(models.OperationSuccessResult, {}, meta)
            if status == 200 and isinstance(payload, dict):
                return preview_model(models.OperationSuccessResult, payload, meta)
            raise CloudResponseContractError("$.status" if status not in (200, 204) else "$", meta)
        if status != 204 or payload is not UNSET:
            raise CloudResponseContractError("$.status" if status != 204 else "$", meta)
        return preview_model(models.SandboxInfo, {}, meta)
