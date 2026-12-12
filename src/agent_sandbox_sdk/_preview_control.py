"""Current Express Sandbox operations for the preview distribution."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
import json
import re
from urllib.parse import urlencode

import httpx

from . import _models as models
from . import _team_key_resources as resources
from ._common import UNSET
from ._control import CloudResponseContractError, _metadata, _service_error, _snake, preview_model
from ._data import _REGIONAL_DOMAIN, _header_text
from ._preview_keys import PreviewTeamKeys
from ._connection_options import active, http_options, send_control, send_control_async
from ._transport import PreviewUnsupportedError, _client_timeout, _endpoint_url, _headers, _path_segment, _result


_ID = re.compile(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?")
_ACTIONS = {
    "CreateSandbox", "GetSandbox", "DeleteSandbox", "UpdateSandbox",
    "ListSandboxes", "PauseSandbox", "ConnectSandbox", "AllocateSandboxL4Endpoint", "AppendSandboxMounts",
}


def _sandbox_fields(data, meta, *, expected_id, team, connection=False, require_envd_auth=True):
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

    snapshot_id = data.get("snapshotID") or data.get("snapshotId")
    if isinstance(snapshot_id, str) and snapshot_id:
        result["snapshotId"] = snapshot_id

    metadata = data.get("metadata")
    if metadata is not None:
        if not isinstance(metadata, dict):
            raise CloudResponseContractError("$.metadata", meta)
        result["metadata"] = dict(metadata)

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

    if not connection and "volumeMounts" in data:
        mounts = data["volumeMounts"]
        if not isinstance(mounts, list) or not all(isinstance(m, dict) for m in mounts):
            raise CloudResponseContractError("$.volumeMounts", meta)
        result["volumeMounts"] = [{k: m[k] for k in ("name", "path") if k in m} for m in mounts]

    network = data.get("network")
    if network is not None and not isinstance(network, dict):
        raise CloudResponseContractError("$.network", meta)
    values = {key: value for key, value in (network or {}).items()
              if key in {"allowPublicTraffic", "maskRequestHost", "allowOut", "denyOut"} and value is not None}
    if not connection and "domain" in data:
        result["sandboxDomain"] = data["domain"]
    if network is not None:
        if "httpsPorts" in network:
            values["httpsPorts"] = network["httpsPorts"]
        if "egressProxy" in network:
            proxy = network["egressProxy"]
            if isinstance(proxy, dict):
                proxy = {key: proxy[key] for key in ("address", "username") if key in proxy}
            values["egressProxy"] = proxy
    if network is not None and "rules" in network:
        values["rules"] = network["rules"]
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
            if old == "envdAccessToken" and data.get(old) is None and not require_envd_auth:
                continue
            if not _header_text(data.get(old)):
                raise CloudResponseContractError("$." + old, meta)
            result[new] = data[old]
        if data.get("trafficAccessToken") is not None:
            result["trafficAccessToken"] = data["trafficAccessToken"]
    return result


def _receipt_fields(data, *, detail=False):
    keys = ("clientID", "alias", "envdVersion", "memoryMB", "diskSizeMB", "accountID", "userID",
            "sandboxIdleTimeoutInSeconds", "secure")
    if detail:
        keys += ("envdAccessToken",)
    return {key: data[key] for key in keys if key in data and type(data[key]) in (str, int, bool, type(None))}


def _only(action, values, allowed):
    unknown = sorted(set(values) - set(allowed))
    if unknown:
        raise PreviewUnsupportedError(action, "unsupported current API fields: " + ", ".join(_snake(key) for key in unknown))


def _oauth_rules(oauth, network):
    """Translate supported provider options into the gateway's identity rule."""
    _only("CreateSandbox", oauth, {"m2m", "userFederation", "userId", "jwt", "authorizationState", "callbackUrl"})
    headers = {}
    if "m2m" in oauth:
        providers = {}
        for entry in oauth["m2m"]:
            _only("CreateSandbox", entry, {"provider", "scopes", "customParameters"})
            name = entry["provider"]
            if name in providers:
                raise ValueError("duplicate OAuth M2M provider")
            providers[name] = {k: v for k, v in entry.items() if k != "provider"}
        headers["fc.sandbox.identity.oauth.m2m.options"] = json.dumps(providers, separators=(",", ":"))
    rules = network.get("rules") or {}
    for entry in oauth.get("userFederation", []):
        _only("CreateSandbox", entry, {"provider"})
        # The gateway selects the provider at the actual business host/header.
        reference = "${fc.sandbox.identity.oauth.userFederation:" + entry["provider"] + "}"
        if not any(reference in text for host, items in rules.items() if host != "@fc.sandbox.identity"
                   for rule in items for text in rule.get("transform", {}).get("headers", {}).values()):
            raise ValueError("user_federation requires the provider reference in a destination network rule")
    for field, suffix in (("userId", "userId"), ("jwt", "jwt"), ("authorizationState", "state"),
                          ("callbackUrl", "callbackUrl")):
        if field in oauth:
            headers["fc.sandbox.identity.oauth.userFederation." + suffix] = oauth[field]
    if headers:
        rules.setdefault("@fc.sandbox.identity", []).append({"transform": {"headers": headers}})
        network["rules"] = rules


def _create_body(body):
    body = deepcopy(body)
    action = "CreateSandbox"
    _only(action, body, {"templateId", "templateName", "snapshotName", "snapshotId", "timeout", "onTimeout",
                         "autoResume", "autoPauseMemory", "metadata", "envVars", "network", "volumeMounts", "iam", "mcp",
                         "sandboxId", "ingressVpcConfig", "egressVpcConfig", "layerTemplateMounts", "secure"})
    source = next(key for key in ("templateId", "templateName", "snapshotId", "snapshotName") if key in body)
    body["templateID"] = body.pop(source)
    body.setdefault("secure", True)
    if "onTimeout" in body:
        on_timeout = body.pop("onTimeout")
        body["autoPause"] = on_timeout in ("pause", "pause_filesystem")
        if on_timeout == "pause_filesystem":
            body["autoPauseMemory"] = False
    if "autoResume" in body:
        if body["autoResume"] and not body.get("autoPause"):
            raise PreviewUnsupportedError(action, "auto_resume=True requires on_timeout='pause' on this service")
        body["autoResume"] = {"enabled": body["autoResume"]}

    metadata = dict(body.get("metadata", {}))
    if "layerTemplateMounts" in body:
        mounts = [{"mountPath": row["mountDir"], "layerTemplates": row["layerTemplates"]}
                  for row in body.pop("layerTemplateMounts")]
        metadata["layerTemplateMounts"] = json.dumps(mounts, separators=(",", ":"))
    for field, key in (("ingressVpcConfig", "portforwardvpc"), ("egressVpcConfig", "vpc")):
        if field in body:
            metadata["fc.sandbox.network." + key] = json.dumps(body.pop(field), separators=(",", ":"))
    if "sandboxId" in body:
        metadata["fc.sandbox.id"] = body.pop("sandboxId")
    if "managedIdentity" in body.get("iam", {}):
        identity = body["iam"].pop("managedIdentity")
        if not body["iam"]:
            del body["iam"]
        _only(action, identity, {"name", "sessionPolicy", "roleDomains", "failStrategy", "oauth"})
        if "oauth" in identity:
            _oauth_rules(identity["oauth"], body.setdefault("network", {}))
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
    allowed = {"allowInternetAccess", "allowOut", "denyOut", "rules", "httpsPorts"}
    if creation:
        allowed.update(("allowPublicTraffic", "maskRequestHost"))
    _only(action, network, allowed)
    for host, rules in (network.get("rules") or {}).items():
        for rule in rules:
            transform = rule.get("transform", {})
            headers = transform.get("headers", {})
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
    suffix = "/sandboxes"
    if "sandboxId" in path:
        sid = path["sandboxId"]
        if sid in (".", ".."):
            raise ValueError("invalid sandbox_id")
        suffix += "/" + _path_segment(sid)
    if action == "ListSandboxes":
        _only(action, query, {"nextToken", "state", "maxResults", "metadata", "order", "startedAfter"})
        params = {key: query[key] for key in ("order", "startedAfter") if key in query}
        params["limit"] = query.get("maxResults", 20)
        if "state" in query:
            params["state"] = ",".join(query["state"])
        if "metadata" in query:
            params["metadata"] = urlencode(query["metadata"])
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
    if action == "AppendSandboxMounts":
        return "POST", suffix + "/fc-volume-mounts", {}, body
    if action == "PauseSandbox":
        return "POST", suffix + "/pause", {}, body
    if action == "ConnectSandbox":
        return "POST", suffix + "/connect", {}, body
    if set(body) == {"timeout"}:
        return "POST", suffix + "/timeout", {}, body
    if set(body) == {"network"}:
        return "PUT", suffix + "/network", {}, _network(action, body["network"], creation=False)
    raise PreviewUnsupportedError(action, "use one timeout or one current network update per call")


class CurrentSandboxApi:
    def __init__(self, owner, pop_endpoint, endpoint, api_key, team_id, create_if_missing):
        cloud = _endpoint_url(pop_endpoint)
        match = re.fullmatch(r"sandbox\.([a-z0-9-]+)\.aliyuncs\.com", cloud.host)
        self._connection_defaults = owner._connection_defaults
        self._transport = owner._transport
        self._owner = owner
        self.endpoint = _endpoint_url(endpoint) if endpoint is not None else None
        self._region = None
        if self.endpoint is not None and self.endpoint.scheme == "https" and self.endpoint.port is None:
            if self.endpoint.host.startswith("api."):
                identified = _REGIONAL_DOMAIN.fullmatch(self.endpoint.host.removeprefix("api."))
                self._region = identified[1].removesuffix("-vpc") if identified else None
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
        return action in _ACTIONS or (self._owner._use_team_key_resources and action in resources.SNAPSHOTS)

    def _prepare(self, action, options):
        if self.endpoint is None:
            raise PreviewUnsupportedError(action, "set sandbox_endpoint for the current Team-key service with a custom POP origin")
        team = options["path"].get("teamId", self._team_id)
        if self._key is not None and team != self._team_id:
            raise ValueError("team_id differs from the configured api_key_team_id")
        builder = resources.request if action in resources.SNAPSHOTS or action in resources.CATALOGS else _request
        method, path, query, body = builder(action, options["path"], options["query"], options["body"])
        headers = _headers(options["headers"])
        if any(k.startswith(("x-acs-", "e2b-")) for k in headers):
            raise ValueError("POP and E2B credential or routing headers cannot be set on current Sandbox calls")
        timeout = _client_timeout(options["request_timeout"])
        return team, dict(method=method, url=self.endpoint.join(path), params=query, json=body, headers=headers), timeout

    def call(self, cls, action, options):
        team, request, timeout = self._prepare(action, options)
        request["headers"]["X-API-Key"] = self._key or self._keys.get(team, request_timeout=options["request_timeout"])
        return self.send_prepared(cls, action, options, request, timeout)

    def send_prepared(self, cls, action, options, request, timeout):
        def send(limit):
            prepared = httpx.Request(**request)
            client = self._transport._configured_client(prepared, limit)
            if client is not None:
                return self._transport._configured_result(client.send(prepared, auth=None, follow_redirects=False))
            with httpx.Client(timeout=_client_timeout(limit), follow_redirects=False,
                    **http_options(self._connection_defaults)) as client:
                return self._transport._direct_result(client.send(prepared))

        response = send_control(
            action, options["request_timeout"], send, method=request["method"], settings=self._connection_defaults,
            retry_window=self._transport._retry_window(self.endpoint, options["request_timeout"]),
        )
        return self._finish(cls, action, options, response)

    async def call_async(self, cls, action, options):
        team, request, timeout = self._prepare(action, options)
        request["headers"]["X-API-Key"] = self._key or await self._keys.get_async(team, request_timeout=options["request_timeout"])
        return await self.send_prepared_async(cls, action, options, request, timeout)

    async def send_prepared_async(self, cls, action, options, request, timeout):
        async def send(limit):
            prepared = httpx.Request(**request)
            client = self._transport._configured_client(prepared, limit, asynchronous=True)
            if client is not None:
                return self._transport._configured_result(await client.send(prepared, auth=None, follow_redirects=False))
            async with httpx.AsyncClient(timeout=_client_timeout(limit), follow_redirects=False,
                    **http_options(self._connection_defaults, asynchronous=True)) as client:
                return self._transport._direct_result(await client.send(prepared), asynchronous=True)

        response = await send_control_async(
            action, options["request_timeout"], send, method=request["method"], settings=self._connection_defaults,
            retry_window=self._transport._retry_window(self.endpoint, options["request_timeout"], asynchronous=True),
        )
        return self._finish(cls, action, options, response)

    def _finish(self, cls, action, options, response):
        path = options["path"]
        status, headers, payload = response
        meta = _metadata(status, headers, payload)
        if not 200 <= status < 300:
            error = payload if isinstance(payload, dict) else {}
            raise _service_error(status, headers, error, meta)
        if action in resources.SNAPSHOTS or action in resources.CATALOGS:
            return resources.result(action, status, headers, payload, meta)
        if action in ("CreateSandbox", "ConnectSandbox"):
            if status not in (200, 201):
                raise CloudResponseContractError("$.status", meta)
            sid = payload.get("sandboxID") if isinstance(payload, dict) else None
            try:
                requested_id = options["body"].get("sandboxId") if action == "CreateSandbox" else path["sandboxId"]
                requested_secure = active().require_envd_auth
                if action == "CreateSandbox":
                    requested_secure = options["body"].get("secure", True)
                require_envd_auth = not (isinstance(payload, dict) and payload.get("secure", requested_secure) is False)
                fields = _sandbox_fields(payload, meta, expected_id=requested_id,
                                         team=path["teamId"], connection=True, require_envd_auth=require_envd_auth)
                version = payload.get("envdVersion")
                expected_version = options.get("expected_envd_version")
                if not _header_text(version) or (expected_version and expected_version != version):
                    raise CloudResponseContractError("$.envdVersion", meta)
                receipt = {"sandbox": fields}
                for name in ("code", "message"):
                    if isinstance(payload.get(name), str):
                        receipt[name] = payload[name]
                result = preview_model(models.SandboxConnectionResult, receipt, meta)
                result = replace(result, sandbox=replace(result.sandbox, extra_fields=_receipt_fields(payload)))
                origin = None
                issued = _REGIONAL_DOMAIN.fullmatch(result.sandbox.domain)
                same_custom_domain = (
                    self._region is None and self.endpoint.scheme == "https"
                    and self.endpoint.host == "api." + result.sandbox.domain
                )
                if (issued and issued[1].removesuffix("-vpc") == self._region) or same_custom_domain:
                    origin = f"https://49983-{sid}.{result.sandbox.domain}"
                return cls._from_control_result(
                    result, team_id=path["teamId"], sandbox_id=path.get("sandboxId"),
                    connection_data={"envd_version": version, "envd_url": origin, "envd_direct_url": origin,
                                     "require_envd_auth": require_envd_auth},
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
                return replace(preview_model(models.SandboxInfo, fields, meta), extra_fields=_receipt_fields(payload, detail=True))
            if not isinstance(payload, list):
                raise CloudResponseContractError("$", meta)
            page = {"sandboxes": [
                _sandbox_fields(row, meta, expected_id=None, team=path["teamId"]) for row in payload
            ]}
            if headers.get("x-next-token"):
                page["nextToken"] = headers["x-next-token"]
            result = preview_model(models.SandboxPage, page, meta)
            return replace(result, sandboxes=[
                replace(item, extra_fields=_receipt_fields(row)) for item, row in zip(result.sandboxes, payload)
            ])
        if action in ("PauseSandbox", "DeleteSandbox", "AppendSandboxMounts"):
            if status == 204 and payload is UNSET:
                return preview_model(models.OperationSuccessResult, {}, meta)
            if status == 200 and isinstance(payload, dict):
                return preview_model(models.OperationSuccessResult, payload, meta)
            raise CloudResponseContractError("$.status" if status not in (200, 204) else "$", meta)
        if status != 204 or payload is not UNSET:
            raise CloudResponseContractError("$.status" if status != 204 else "$", meta)
        return preview_model(models.SandboxInfo, {}, meta)
