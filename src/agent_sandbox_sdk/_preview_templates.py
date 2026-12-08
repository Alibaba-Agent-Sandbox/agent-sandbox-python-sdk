"""Translate second-generation templates between the public and current Team-scoped APIs."""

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
    if not create and _has_null(public):
        raise PreviewUnsupportedError(action, "the current template update cannot reset overrides with null")
    body = {"name": public["name"], "teamID": team} if create else {}
    if layer:
        body["templateType"] = "layer"
    if "resourceTags" in public:
        body["resourceTags"] = _tags(public["resourceTags"])
    runtime = {_RUNTIME[key]: value for key, value in (public.get("runtimeConfig") or {}).items()
               if key != "allowedVpcs" or value is not None}
    build = public.get("buildConfig", {})
    sandbox = {key: build[key] for key in _BUILD if key in build}
    if create and not layer:
        sandbox["generation"] = 2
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
    if "installStorageClients" in build:
        body["buildConfig"] = {"installStorageClients": build["installStorageClients"]}
    return body


def _request(action, options):
    public_path = options["path"]
    team = public_path["teamId"]
    if not team.strip():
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
    return {k: payload[k] for k in ("code", "message", "requestId") if k in payload}


def _kind(row):
    kind = row.get("templateType")
    if kind == "layer":
        return kind
    sandbox = row.get("runtimeConfig", {}).get("sandboxConfig", {})
    if kind in (None, "", "default") and sandbox.get("generation") == 2:
        return "default"
    return None


def _identify(row, team, expected_id, metadata):
    template_id = row.get("templateID")
    if not isinstance(template_id, str) or not template_id.strip() or (
            expected_id is not None and template_id != expected_id):
        raise CloudResponseContractError("$.templateID", metadata)
    if row.get("teamID") != team:
        raise CloudResponseContractError("$.teamID", metadata)


def _record(row, kind):
    aliases = {"templateId": "templateID", "teamId": "teamID", "resourceGroupId": "resourceGroupID",
               "name": "name", "teamName": "teamName", "createdTime": "createdTime", "status": "status",
               "resourceTags": "resourceTags"}
    data = {key: row[old] for key, old in aliases.items() if old in row}
    data["templateType"] = kind
    runtime = row.get("runtimeConfig", {})
    if kind == "default" and "runtimeConfig" in row:
        data["runtimeConfig"] = {key: runtime[old] for key, old in _RUNTIME.items() if old in runtime}
    sandbox = runtime.get("sandboxConfig", {})
    # The response excludes registry credentials and TLS settings. Only the
    # declared network fields can be exposed as public build configuration.
    build = {k: sandbox[k] for k in _BUILD if k in sandbox}
    stored_build = row.get("buildConfig")
    if isinstance(stored_build, dict) and "installStorageClients" in stored_build:
        build["installStorageClients"] = stored_build["installStorageClients"]
    network = sandbox.get("registryConfig", {}).get("networkConfig", UNSET)
    if isinstance(network, dict):
        build["networkConfig"] = {k: network[k] for k in ("vpcId", "vSwitchId", "securityGroupId") if k in network}
    if build:
        data["buildConfig"] = build
    return data


def _detail(action, request, response, *, has_profile_store=False):
    metadata, row = native_payload("GetTemplate", response)
    _identify(row, request["query"]["teamID"], request["path"]["templateID"], metadata)
    kind = _kind(row)
    if kind is None:
        raise PreviewUnsupportedError(action, "this ordinary template cannot be identified as second generation")
    if action in ("UpdateTemplate", "DeleteTemplate") and kind == "default" and not has_profile_store:
        from ._template_sizes import looks_managed
        if looks_managed(row.get("name")):
            raise PreviewUnsupportedError(action, "configure the Team's template_profile_store to check this template's membership")
    if action == "UpdateTemplate" and kind == "layer":
        raise PreviewUnsupportedError(action, "Layer templates cannot be updated")
    if action == "GetTemplate":
        return preview_model(models.TemplateGetResult, {**_receipt(row), "template": _record(row, kind)}, metadata)
    return None


def _write_result(action, request, response):
    metadata, payload = native_payload(action, response)
    data = _receipt(payload)
    if action == "DeleteTemplate":
        return preview_model(models.OperationSuccessResult, data, metadata)
    template_id = payload.get("templateID")
    if not isinstance(template_id, str) or not template_id.strip() or (
            action == "UpdateTemplate" and template_id != request["path"]["templateID"]):
        raise CloudResponseContractError("$.templateID", metadata)
    # Both writes return a real ID and no template detail. Preserve the write
    # receipt even when the caller does not have permission to read the template.
    data["template"] = {"templateId": template_id}
    model = models.TemplateCreateResult if action == "CreateTemplate" else models.TemplateUpdateResult
    return preview_model(model, data, metadata)


class _Listing:
    """Read mixed native pages without losing a second-generation item at a page boundary."""

    def __init__(self, request):
        self.request = request
        self.limit = request["query"].get("maxResults", 20)
        self.items = []
        self.seen = {request["query"].get("nextToken")}
        self.request["query"]["maxResults"] = self.limit

    def accept(self, response):
        metadata, payload = native_payload("ListTemplates", response)
        rows = payload.get("templates")
        if not isinstance(rows, list) or len(rows) > self.request["query"]["maxResults"]:
            raise CloudResponseContractError("$.templates", metadata)
        for row in rows:
            _identify(row, self.request["query"]["teamID"], None, metadata)
            kind = _kind(row)
            if kind is not None:
                self.items.append(_record(row, kind))
        token = payload.get("nextToken")
        if token and token in self.seen:
            raise CloudResponseContractError("$.nextToken", metadata)
        if token and len(self.items) < self.limit:
            self.seen.add(token)
            self.request["query"] = {**self.request["query"], "maxResults": self.limit - len(self.items),
                                     "nextToken": token}
            return None
        data = {**_receipt(payload), "templates": self.items, "maxResults": self.limit}
        if token:
            data["nextToken"] = token
        return preview_model(models.TemplatePage, data, metadata)


def call(cls, action, options):
    send = cls._client._transport.request
    request = _request(action, options)
    if action == "ListTemplates":
        listing = _Listing(request)
        while True:
            page = listing.accept(send(action, **listing.request))
            if page is not None:
                return page
    if action != "CreateTemplate":
        detail = _detail(action, request, send("GetTemplate", **{**request, "body": UNSET}),
                         has_profile_store=cls._client._profile_store is not None)
        if action == "GetTemplate":
            return detail
    return _write_result(action, request, send(action, **request))


async def call_async(cls, action, options):
    send = cls._client._transport.request_async
    request = _request(action, options)
    if action == "ListTemplates":
        listing = _Listing(request)
        while True:
            page = listing.accept(await send(action, **listing.request))
            if page is not None:
                return page
    if action != "CreateTemplate":
        detail = _detail(action, request, await send("GetTemplate", **{**request, "body": UNSET}),
                         has_profile_store=cls._client._profile_store is not None)
        if action == "GetTemplate":
            return detail
    return _write_result(action, request, await send(action, **request))
