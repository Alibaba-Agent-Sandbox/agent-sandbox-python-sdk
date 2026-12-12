"""Translate template requests and receipts for the current service."""

from . import _models as models
from ._common import UNSET
from ._control import CloudResponseContractError, native_payload, preview_model
from ._transport import PreviewUnsupportedError

ACTIONS = {"CreateTemplate", "GetTemplate", "ListTemplates", "UpdateTemplate", "DeleteTemplate"}
_RUNTIME = {"cpu": "cpu", "memorySize": "memorySize", "diskSize": "diskSize",
            "allowInternetAccess": "internetAccess", "egressVpcConfig": "vpcConfig",
            "allowedVpcs": "vpcBindings", "logConfig": "logConfig"}
_BUILD = ("image", "osType", "steps", "startCommand", "readyCommand")


def _has_null(value):
    return value is None or isinstance(value, dict) and any(_has_null(v) for v in value.values())


def _tags(tags):
    return [{wire: tag[key] for key, wire in (("tagKey", "key"), ("tagValue", "value")) if key in tag}
            for tag in tags]


def _write_body(action, public, team):
    create = action == "CreateTemplate"
    layer = public.get("templateType") == "layer"
    if "clientToken" in public:
        raise PreviewUnsupportedError(action, "the current template API has no client_token")
    if "qos" in public and not (layer and public["qos"] is None):
        raise PreviewUnsupportedError(action, "the current template API has no equivalent qos override")
    runtime_input = public.get("runtimeConfig") or {}
    other_overrides = {key: value for key, value in public.items() if key != "runtimeConfig"}
    if not create and (_has_null(other_overrides) or public.get("runtimeConfig", {}) is None
                       or _has_null({k: v for k, v in runtime_input.items() if k != "allowedVpcs"})):
        raise PreviewUnsupportedError(action, "the current template update cannot reset overrides with null")
    body = {}
    if create:
        body["name"] = public["name"]
        if team is not UNSET:
            body["teamID"] = team
        elif layer:
            raise ValueError("Layer templates require team_id")
    if "plan" in public:
        body["plan"] = public["plan"]
    if layer:
        body["templateType"] = "layer"
    if "resourceTags" in public:
        body["resourceTags"] = _tags(public["resourceTags"])
    runtime = {wire: runtime_input[key] for key, wire in _RUNTIME.items() if key in runtime_input}
    build = public.get("buildConfig", {})
    sandbox = {key: build[key] for key in (*_BUILD, "registryType", "acrInstanceId") if key in build}
    if create and sandbox.get("registryType") == "acree" and not sandbox.get("acrInstanceId", "").strip():
        raise ValueError("source registry_type acree requires acr_instance_id")
    sandbox.update(runtime_input.get("sandboxConfig", {}))
    if create and not layer:
        sandbox.setdefault("generation", 2)
    registry = build.get("registryConfig", {}).copy()
    network_key = "vpcConfig" if create else "networkConfig"
    if network_key in build:
        registry["networkConfig"] = build[network_key]
    if registry or "registryConfig" in build:
        sandbox["registryConfig"] = registry
    if sandbox:
        runtime["sandboxConfig"] = sandbox
    if runtime or isinstance(public.get("runtimeConfig"), dict):
        body["runtimeConfig"] = runtime
    actions = {key: build[key] for key in ("copy", "envdInject", "installStorageClients") if key in build}
    if actions or ("buildConfig" in public and not build):
        body["buildConfig"] = actions
    return body


def _request(action, options):
    public_path = options["path"]
    team = public_path.get("teamId", UNSET)
    if team is not UNSET and not team.strip():
        raise ValueError("team_id must identify a Team")
    path = {"templateID": public_path["templateId"]} if "templateId" in public_path else {}
    query = {"teamID": team} if action != "CreateTemplate" else {}
    query.update(options["query"])
    if "resourceTags" in query:
        query["resourceTags"] = _tags(query["resourceTags"])
    if query.get("nextToken", UNSET) is None:
        del query["nextToken"]
    body = options["body"]
    if action in {"CreateTemplate", "UpdateTemplate"}:
        body = _write_body(action, body, team)
    return {**options, "path": path, "query": query, "body": body}


def _receipt(payload):
    return {k: payload[k] for k in ("code", "message", "requestId", "success", "httpStatusCode") if k in payload}


def _identify(row, team, expected_id, metadata, path="$"):
    if not isinstance(row, dict):
        raise CloudResponseContractError(path, metadata)
    template_id = row.get("templateID")
    if not isinstance(template_id, str) or not template_id.strip() or (
            expected_id is not None and template_id != expected_id):
        raise CloudResponseContractError(f"{path}.templateID", metadata)
    if row.get("teamID") != team:
        raise CloudResponseContractError(f"{path}.teamID", metadata)


def _record(row):
    aliases = {"templateId": "templateID", "teamId": "teamID", "resourceGroupId": "resourceGroupID",
               "name": "name", "teamName": "teamName", "createdTime": "createdTime", "status": "status",
               "resourceTags": "resourceTags", "templateType": "templateType"}
    data = {key: row[old] for key, old in aliases.items() if old in row}
    runtime = row.get("runtimeConfig", {})
    sandbox = runtime.get("sandboxConfig", {})
    if "runtimeConfig" in row:
        data["runtimeConfig"] = {key: runtime[old] for key, old in _RUNTIME.items() if old in runtime}
        if "generation" in sandbox:
            data["runtimeConfig"]["sandboxConfig"] = {"generation": sandbox["generation"]}
    # The response excludes registry credentials and TLS settings. Only the
    # declared network fields can be exposed as public build configuration.
    build = {k: sandbox[k] for k in (*_BUILD, "acrInstanceId", "registryType") if k in sandbox}
    stored_build = row.get("buildConfig")
    if isinstance(stored_build, dict):
        build.update({k: stored_build[k] for k in ("envdInject", "installStorageClients") if k in stored_build})
        if isinstance(copy := stored_build.get("copy"), dict):
            build["copy"] = {k: copy[k] for k in ("enabled", "image", "registryType", "acrInstanceId") if k in copy}
    network = sandbox.get("registryConfig", {}).get("networkConfig", UNSET)
    if isinstance(network, dict):
        build["networkConfig"] = {k: network[k] for k in ("vpcId", "vSwitchId", "securityGroupId") if k in network}
    if build:
        data["buildConfig"] = build
    return data


def _detail(request, response):
    metadata, row = native_payload("GetTemplate", response)
    _identify(row, request["query"]["teamID"], request["path"]["templateID"], metadata)
    return preview_model(models.TemplateGetResult, {**_receipt(row), "template": _record(row)}, metadata)


def _write_result(action, request, response):
    metadata, payload = native_payload(action, response)
    if action == "DeleteTemplate":
        # The native template service can include its business status in addition
        # to the code, message and request ID of a public acknowledgement.
        return models.OperationSuccessResult(
            api_metadata=metadata, code=payload.get("code", UNSET), message=payload.get("message", UNSET),
            request_id=payload.get("requestId", UNSET),
            extra_fields={name: payload[name] for name in ("success", "httpStatusCode") if name in payload},
        )
    data = _receipt(payload)
    template_id = payload.get("templateID")
    if not isinstance(template_id, str) or not template_id.strip() or (
            action == "UpdateTemplate" and template_id != request["path"]["templateID"]):
        raise CloudResponseContractError("$.templateID", metadata)
    # Both writes return a real ID and no template detail. Preserve the write
    # receipt even when the caller does not have permission to read the template.
    data["template"] = {"templateId": template_id}
    model = models.TemplateCreateResult if action == "CreateTemplate" else models.TemplateUpdateResult
    return preview_model(model, data, metadata)


def _page(request, response):
    metadata, payload = native_payload("ListTemplates", response)
    rows = payload.get("templates")
    limit = request["query"].get("maxResults")
    if not isinstance(rows, list) or (limit is not None and len(rows) > limit):
        raise CloudResponseContractError("$.templates", metadata)
    items = []
    for index, row in enumerate(rows):
        _identify(row, request["query"]["teamID"], None, metadata, f"$.templates[{index}]")
        items.append(_record(row))
    data = {**_receipt(payload), "templates": items}
    if "maxResults" in payload:
        data["maxResults"] = payload["maxResults"]
    if token := payload.get("nextToken"):
        data["nextToken"] = token
    return preview_model(models.TemplatePage, data, metadata)


def _response(action, request, response):
    if action == "ListTemplates":
        return _page(request, response)
    if action == "GetTemplate":
        return _detail(request, response)
    return _write_result(action, request, response)


def call(cls, action, options):
    request = _request(action, options)
    return _response(action, request, cls._client._transport.request(action, **request))


async def call_async(cls, action, options):
    request = _request(action, options)
    return _response(action, request, await cls._client._transport.request_async(action, **request))
