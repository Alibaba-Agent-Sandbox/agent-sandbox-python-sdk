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
from ._control import CloudResponseContractError, _int32, _metadata, _service_error, _snake, preview_model
from ._data import _INSTANCE_ID, _REGIONAL_DOMAIN, _RouteConflict, _header_text
from ._preview_keys import PreviewTeamKeys
from ._connection_options import active, http_options, send_control, send_control_async
from ._transport import PreviewUnsupportedError, _client_timeout, _endpoint_url, _headers, _path_segment, _result


_REPLACEMENTS_HEADER = "fc.sandbox.network.header-value-replacements"
_ACTIONS = {
    "CreateSandbox", "GetSandbox", "DeleteSandbox", "UpdateSandbox",
    "ListSandboxes", "PauseSandbox", "ConnectSandbox", "AllocateSandboxL4Endpoint", "AppendSandboxMounts",
}


def _owned_create_identity(data, team_id, requested_id):
    sandbox_id = data.get("sandboxID", data.get("sandboxId"))
    if not isinstance(sandbox_id, str) or not sandbox_id or requested_id not in (None, sandbox_id):
        return UNSET
    if any(data.get(key) not in (None, team_id) for key in ("teamID", "teamId")):
        return UNSET
    return sandbox_id


def _sandbox_fields(data, meta, *, expected_id, team, connection=False, require_envd_auth=True):
    """Translate fields from this receipt. Team routing and method arguments are separate."""
    if not isinstance(data, dict):
        raise CloudResponseContractError("$", meta)
    sid = data.get("sandboxID")
    if not isinstance(sid, str) or not sid or (expected_id is not None and sid != expected_id):
        raise CloudResponseContractError("$.sandboxID", meta)
    result = {"sandboxId": sid}
    for spelling in ("teamID", "teamId"):
        if data.get(spelling) is not None:
            if data[spelling] != team:
                raise CloudResponseContractError("$." + spelling, meta)
            result["teamId"] = data[spelling]
    if not connection and not isinstance(data.get("state"), str):
        raise CloudResponseContractError("$.state", meta)
    for name in ("state", "startedAt", "endAt"):
        if data.get(name) is not None:
            result[name] = data[name]
    template = data.get("templateID")
    if isinstance(template, str):
        result["templateId"] = template
    elif not connection and template is not None:
        raise CloudResponseContractError("$.templateID", meta)

    for key in ("snapshotID", "snapshotId"):
        if isinstance(data.get(key), str):
            result["snapshotId"] = data[key]
            break

    for key in ("templateName", "resourceTags"):
        if key in data:
            result[key] = data[key]

    metadata = data.get("metadata")
    if metadata is not None:
        if not isinstance(metadata, dict):
            raise CloudResponseContractError("$.metadata", meta)
        result["metadata"] = dict(metadata)

    if data.get("cpuCount") is not None:
        result["cpu"] = data["cpuCount"]
    for old, new in (("memoryMB", "memorySize"), ("diskSizeMB", "diskSize")):
        if data.get(old) is None:
            continue
        size = data[old]
        if type(size) is not int:
            raise CloudResponseContractError("$." + old, meta)
        # The hosted gateway and POP report the same allocation in MB.
        if _int32(size):
            result[new] = size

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
    if "allowInternetAccess" in data:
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
    # Preserve service extensions, but keep adapted and credential-bearing values
    # in their explicit fields instead of copying raw connection/auth objects.
    excluded = {
        "sandboxID", "templateID", "templateName", "resourceTags", "metadata", "state", "startedAt", "endAt",
        "snapshotID", "snapshotId", "network", "lifecycle", "domain", "teamID", "teamId", "allowInternetAccess",
        "volumeMounts", "envdAccessToken", "accessToken", "trafficAccessToken", "apiKey", "accessKeyId",
        "accessKeySecret", "securityToken", "token", "password", "iam", "oauth", "envVars",
    }
    if detail:
        # Existing public envd_access_token reads this explicitly declared value.
        excluded.remove("envdAccessToken")
    return {key: value for key, value in data.items() if key not in excluded}


def _only(action, values, allowed):
    unknown = sorted(set(values) - set(allowed))
    if unknown:
        raise PreviewUnsupportedError(action, "unsupported current API fields: " + ", ".join(_snake(key) for key in unknown))


def _oauth_rules(oauth, network):
    """Translate supported provider options into the gateway's identity rule."""
    headers = {}
    if "m2m" in oauth:
        providers = {}
        for entry in oauth["m2m"]:
            name = entry["provider"]
            if name in providers:
                raise ValueError("duplicate OAuth M2M provider")
            providers[name] = {k: v for k, v in entry.items() if k != "provider"}
        headers["fc.sandbox.identity.oauth.m2m.options"] = json.dumps(providers, separators=(",", ":"))
    for field, suffix in (("userId", "userId"), ("jwt", "jwt"), ("authorizationState", "state"),
                          ("callbackUrl", "callbackUrl")):
        if field in oauth:
            headers["fc.sandbox.identity.oauth.userFederation." + suffix] = oauth[field]
    if headers:
        rules = network.get("rules") or {}
        rules.setdefault("@fc.sandbox.identity", []).append({"transform": {"headers": headers}})
        network["rules"] = rules


def _create_body(body):
    body = deepcopy(body)
    if "templateName" in body:
        body["templateName"] = body.pop("templateName")
    else:
        source = next(key for key in ("templateId", "snapshotId", "snapshotName") if key in body)
        body["templateID"] = body.pop(source)
    body.setdefault("secure", True)
    if "onTimeout" in body:
        on_timeout = body.pop("onTimeout")
        body["autoPause"] = on_timeout in ("pause", "pause_filesystem")
        if on_timeout == "pause_filesystem":
            if body.get("autoPauseMemory") is True:
                raise ValueError("auto_pause_memory=True conflicts with on_timeout='pause_filesystem'")
            body["autoPauseMemory"] = False
    if "autoResume" in body:
        body["autoResume"] = {"enabled": body["autoResume"]}

    metadata = dict(body.get("metadata") or {})
    if "layerTemplateMounts" in body:
        mounts = [{"mountPath": row["mountDir"], "layerTemplates": row["layerTemplates"]}
                  for row in body.pop("layerTemplateMounts")]
        metadata["layerTemplateMounts"] = json.dumps(mounts, separators=(",", ":"))
    for field, key in (("ingressVpcConfig", "portforwardvpc"), ("egressVpcConfig", "vpc")):
        if field in body:
            metadata["fc.sandbox.network." + key] = json.dumps(body.pop(field), separators=(",", ":"))
    if "sandboxId" in body:
        metadata["fc.sandbox.id"] = body.pop("sandboxId")
    if body.get("network") is not None:
        network = _network(body["network"])
        if "allow_internet_access" in network:
            body["allow_internet_access"] = network.pop("allow_internet_access")
        if network or not body["network"]:
            body["network"] = network
        else:
            del body["network"]
    if "managedIdentity" in body.get("iam", {}):
        identity = body["iam"].pop("managedIdentity")
        if not body["iam"]:
            del body["iam"]
        if "oauth" in identity:
            network = body.get("network") or {}
            _oauth_rules(identity["oauth"], network)
            if network:
                body["network"] = network
        for field, suffix in (("name", "name"), ("sessionPolicy", "role.policy"),
                              ("roleDomains", "role.domains"), ("failStrategy", "role.failStrategy")):
            if field in identity:
                value = identity[field]
                metadata["fc.sandbox.identity." + suffix] = (json.dumps(value, separators=(",", ":"))
                                                             if field in {"sessionPolicy", "roleDomains"} else value)
    if metadata:
        body["metadata"] = metadata
    return body


def _network(values):
    network = deepcopy(values)
    for rules in (network.get("rules") or {}).values():
        for rule in rules:
            transform = rule.get("transform", {})
            headers = transform.get("headers", {})
            if "headerValueReplacements" in transform:
                headers[_REPLACEMENTS_HEADER] = json.dumps(
                    transform.pop("headerValueReplacements"), separators=(",", ":"))
            if "tlsSkipVerify" in transform:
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
        suffix += "/" + _path_segment(path["sandboxId"])
    if action == "ListSandboxes":
        if query.get("resourceTags") == []:
            del query["resourceTags"]
        _only(action, query, {"nextToken", "state", "maxResults", "metadata", "order", "startedAfter"})
        params = {key: query[key] for key in ("order", "startedAfter") if key in query}
        if "maxResults" in query:
            params["limit"] = query["maxResults"]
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
        return "PUT", suffix + "/network", {}, _network(body["network"])
    raise PreviewUnsupportedError(action, "update timeout and network in separate calls")


class CurrentSandboxApi:
    def __init__(self, owner, pop_endpoint, endpoint, api_key, team_id):
        cloud = _endpoint_url(pop_endpoint)
        match = re.fullmatch(r"sandbox(?:-vpc)?\.([a-z0-9-]+)\.aliyuncs\.com", cloud.host)
        self._connection_defaults = owner._connection_defaults
        self._transport = owner._transport
        self._owner = owner
        self.endpoint = _endpoint_url(endpoint) if endpoint is not None else None
        self._region = None
        if self.endpoint is not None and self.endpoint.scheme == "https" and self.endpoint.port is None:
            if self.endpoint.host.startswith("api."):
                identified = _REGIONAL_DOMAIN.fullmatch(self.endpoint.host.removeprefix("api."))
                self._region = identified[1] if identified else None
        if (match and cloud.scheme == "https" and cloud.port is None and self._region is not None
                and match[1].removesuffix("-vpc") != self._region.removesuffix("-vpc")):
            raise ValueError("official POP and Sandbox endpoints must use the same region")
        if (api_key is None) != (team_id is None):
            raise ValueError("api_key and api_key_team_id must be configured together")
        if api_key is not None and (not _header_text(api_key) or not isinstance(team_id, str) or not team_id.strip()):
            raise ValueError("invalid preview API key or Team binding")
        if self.endpoint is None and api_key is not None:
            raise ValueError("an explicit sandbox_endpoint is required with a custom POP endpoint")
        self._key = api_key
        self._team_id = team_id
        self._keys = PreviewTeamKeys(owner)

    def handles(self, action):
        return action in _ACTIONS or (self._owner._use_team_key_resources and action in resources.SNAPSHOTS)

    def automatic_route(self, sandbox):
        domain = sandbox.domain
        if self.endpoint is None or not _header_text(domain) or not _INSTANCE_ID.fullmatch(sandbox.sandbox_id):
            return None, None
        issued = _REGIONAL_DOMAIN.fullmatch(domain.lower())
        same_custom = (self._region is None and self.endpoint.scheme == "https" and self.endpoint.port is None
                       and self.endpoint.host == "api." + domain.lower())
        if (issued and self._region == issued[1] + "-vpc"
                and self.endpoint.host.endswith("-vpc.sandbox.aliyuncs.com")):
            # A replay can retain the original public domain. The selected
            # official private gateway identifies the same region's data suffix.
            domain = self.endpoint.host.removeprefix("api.")
        elif not ((issued and self._region in (issued[1], issued[1].removesuffix("-vpc"))) or same_custom):
            return None, None
        return f"https://49983-{sandbox.sandbox_id}.{domain}", domain

    def _prepare(self, action, options):
        if self.endpoint is None:
            raise PreviewUnsupportedError(action, "set sandbox_endpoint for the current Team-key service with a custom POP origin")
        team = options["path"].get("teamId", self._team_id)
        if self._key is not None and team != self._team_id:
            raise ValueError("team_id differs from the configured api_key_team_id")
        builder = resources.request if action in resources.GATEWAY_OPERATIONS else _request
        method, path, query, body = builder(action, options["path"], options["query"], options["body"])
        headers = _headers(options["headers"])
        if options.get("header"):
            key = options["header"]["Idempotency-Key"]
            if not _header_text(key):
                raise ValueError("idempotency_key must be a nonempty ASCII HTTP header value")
            headers["Idempotency-Key"] = key
        if any(k.startswith(("x-acs-", "e2b-")) for k in headers):
            raise ValueError("POP and E2B credential or routing headers cannot be set on current Sandbox calls")
        timeout = _client_timeout(options["request_timeout"])
        return team, dict(method=method, url=self.endpoint.join(path), params=query, json=body, headers=headers), timeout

    def call(self, cls, action, options):
        team, request, timeout = self._prepare(action, options)
        state = options.get("_state")
        key = self._key or (state.get("api_key") if state is not None else None)
        if key is None:
            key = self._keys.get(team, request_timeout=options["request_timeout"])
        if state is not None:
            state["api_key"] = key
        request["headers"]["X-API-Key"] = key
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
        state = options.get("_state")
        key = self._key or (state.get("api_key") if state is not None else None)
        if key is None:
            key = await self._keys.get_async(team, request_timeout=options["request_timeout"])
        if state is not None:
            state["api_key"] = key
        request["headers"]["X-API-Key"] = key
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
        if action == "CheckTemplateAlias" and status in (403, 404):
            # Only the alias lookup has these E2B meanings. Key lookup errors
            # are raised before reaching this point.
            return status == 403
        if not 200 <= status < 300:
            error = payload if isinstance(payload, dict) else {}
            sandbox_id = UNSET
            if action == "CreateSandbox":
                sandbox_id = _owned_create_identity(error, path["teamId"], options["body"].get("sandboxId"))
            raise _service_error(status, headers, error, meta, sandbox_id=sandbox_id)
        if action in resources.GATEWAY_OPERATIONS:
            return resources.result(action, status, headers, payload, meta)
        if action in ("CreateSandbox", "ConnectSandbox"):
            if status not in (200, 201):
                raise CloudResponseContractError("$.status", meta)
            try:
                requested_id = (options["body"].get("sandboxId") or None) if action == "CreateSandbox" else path["sandboxId"]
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
                origin, port_domain = self.automatic_route(result.sandbox)
                return cls._from_control_result(
                    result, team_id=path["teamId"], sandbox_id=path.get("sandboxId"),
                    connection_data={"envd_version": version, "envd_url": origin, "envd_direct_url": origin,
                                     "port_domain": port_domain, "require_envd_auth": require_envd_auth},
                )
            except (CloudResponseContractError, ValueError, TypeError) as cause:
                error = cause if isinstance(cause, CloudResponseContractError) else CloudResponseContractError("$.connection", meta)
                if isinstance(cause, _RouteConflict):
                    error.message = str(cause)
                    error.args = (error.message,)
                if action == "CreateSandbox" and isinstance(payload, dict):
                    sandbox_id = _owned_create_identity(payload, path["teamId"], requested_id)
                    if sandbox_id is not UNSET:
                        error.sandbox_id = sandbox_id
                        if isinstance(payload.get("templateID"), str):
                            error.template_id = payload["templateID"]
                raise error from None
        if action == "AllocateSandboxL4Endpoint":
            if status != 200:
                raise CloudResponseContractError("$.status", meta)
            if not isinstance(payload, dict) or not isinstance(payload.get("host"), str):
                raise CloudResponseContractError("$.host", meta)
            for field in ("port", "internalPort"):
                if type(payload.get(field)) is not int or not _int32(payload[field]):
                    raise CloudResponseContractError("$." + field, meta)
            if not isinstance(payload.get("protocol"), str):
                raise CloudResponseContractError("$.protocol", meta)
            return preview_model(models.L4EndpointAllocateResult, {"endpoint": payload}, meta).endpoint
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
            if "x-next-token" in headers:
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
        if (status == 204 and payload is UNSET) or (status == 200 and payload == {}):
            return preview_model(models.SandboxInfo, {}, meta)
        if status == 200 and isinstance(payload, dict):
            fields = _sandbox_fields(payload, meta, expected_id=path["sandboxId"], team=path["teamId"])
            return replace(preview_model(models.SandboxInfo, fields, meta), extra_fields=_receipt_fields(payload, detail=True))
        raise CloudResponseContractError("$.status" if status not in (200, 204) else "$", meta)
