"""Translate the public resource contract to the current signed POP operations."""

from __future__ import annotations

import hashlib
import json
from dataclasses import replace
from decimal import Decimal
from types import MappingProxyType

from . import _models as models
from ._common import UNSET
from ._control import _typed, CloudResponseContractError, _expanded, native_payload, preview_model
from ._native_schema import OPERATIONS as NATIVE
from ._schema_data import OPERATIONS
from ._transport import PreviewUnsupportedError


_ACTIONS = {
    "GetTeamQuota": "DescribeQuota", "UpdateTeamQuota": "UpdateQuota", "DeleteTeamQuota": "DeleteQuota",
}
_MAX_PAGE_NUMBER = 10_000
_NUMBERED = {"ListTeams": "teams", "ListApiKeys": "apiKeys"}
_KEY_WRITES_BY_ID = {"UpdateApiKey", "ResetApiKey", "DeleteApiKey"}
# These are wire spellings. Only use them for declared properties of the corresponding object.
_NATIVE_NAMES = {
    "teamId": "teamID", "apiKeyId": "apiKeyID", "userId": "userID", "groupId": "groupID",
    "resourceGroupId": "resourceGroupID", "sandboxId": "sandboxID",
    "snapshotId": "snapshotID", "volumeId": "volumeID", "sourceSandboxId": "sourceSandboxID",
    "accessPointId": "accessPointID", "agenticSpaceId": "agenticSpaceID", "fileSystemId": "fileSystemID",
    "agenticFsVolumeConfig": "agenticFSVolumeConfig", "juiceFsVolumeConfig": "juiceFSVolumeConfig",
    "baseUrl": "baseURL", "allowedVpcs": "vpcBindings", "cpu": "cpuCores",
    "memorySize": "memoryGB", "scalingCpuPerMinute": "scalingCpuCoresPerMinute",
    "createSandboxConcurrency": "createSandboxWithSnapshotConcurrency",
}
_NAME_FIELDS = {"E2BTeam": "teamName", "ApiKey": "apiKeyName", "E2BVolume": "volumeName",
                "JuiceFSVolumeConfig": "volumeName"}


def _private_fields(values, aliases):
    """Map one object level, preserving explicit empties and rejecting unknown names."""
    unknown = values.keys() - aliases.keys()
    if unknown:
        raise ValueError("The current service cannot represent a field in this input object")
    return {aliases[key]: value for key, value in values.items()}


def _storage_input(values, key, aliases):
    if key in values:
        values[key] = _private_fields(values[key], aliases)


def _page_scope(action, options, size, endpoint):
    # This tags a page number with its query; authorization still happens on each signed request.
    filters = {key: value for key, value in options["query"].items() if key not in ("nextToken", "maxResults", "pageNumber")}
    query = json.dumps([str(endpoint), action, options["path"], filters, size],
                       ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    return "preview-page." + hashlib.sha256(query.encode("ascii")).hexdigest() + "."


def _numbered_page(action, options, values, endpoint):
    size = values.pop("maxResults", None)
    if size is not None and not 1 <= size <= 100:
        raise PreviewUnsupportedError(action, "the current service accepts max_results from 1 through 100")
    prefix = _page_scope(action, options, size, endpoint)
    token = values.pop("nextToken", None)
    number = values.pop("pageNumber", 1)
    if token is not None:
        suffix = token.removeprefix(prefix)
        if (not token.startswith(prefix) or not suffix.isascii() or not suffix.isdigit()
                or len(suffix) > 5 or suffix.startswith("0")):
            raise PreviewUnsupportedError(action, "next_token must come from the same preview query")
        number = int(suffix)
        if not 2 <= number <= _MAX_PAGE_NUMBER:
            raise PreviewUnsupportedError(action, "the page number is outside the current service range")
    if number is not None:
        values["pageNumber"] = number
    if size is not None:
        values["pageSize"] = size
    return prefix


def _request_options(action, options, endpoint):
    if OPERATIONS[action].get("api_version"):
        return action, options, None
    native = _ACTIONS.get(action, action)
    supplied_body = options["body"]
    team = options["path"].get("teamId")
    if isinstance(team, str) and not team.strip():
        # A required path identity must not become an account-default body/query on an older route.
        raise ValueError("team_id must identify a Team")
    values = {**options["path"], **options["query"]}
    if supplied_body is not UNSET:
        values.update(supplied_body)
    if "qos" in values:
        raise PreviewUnsupportedError(action, "the current Team plans have no confirmed qos mapping")
    if action == "CreateSnapshot" and values.keys() & {"clientToken", "snapshotRetention"}:
        raise PreviewUnsupportedError(action, "the current snapshot API has no client_token or snapshot_retention")
    if "name" in values:
        private = next((spelling for resource, spelling in (("Team", "teamName"), ("ApiKey", "apiKeyName"),
                       ("Volume", "volumeName")) if resource in action), "name")
        values[private] = values.pop("name")
    if action.endswith("TeamQuota"):
        values["tagValue"] = values.pop("teamId")
        if "memorySize" in values:
            size = values.pop("memorySize")
            if size != -1 and size % 1024:
                raise PreviewUnsupportedError(action, "memory_size must be expressible in whole GB (1024 MB each)")
            values["memoryGB"] = -1 if size == -1 else size // 1024
        if "cpu" in values:
            values["cpu"] = int(values["cpu"])  # the public quota schema enforces whole vCPUs
    if action in {"CreateVolume", "UpdateVolume"}:
        mount = {key: values.pop(key) for key in ("role", "vpcConfig") if key in values}
        if mount:
            values["mountConfig"] = mount
        _storage_input(values, "agenticFsVolumeConfig", {"serverAddr": "serverAddr", "groupId": "groupID",
                                                        "userId": "userID"})
        _storage_input(values, "juiceFsVolumeConfig", {"name": "volumeName", "baseUrl": "baseURL",
                                                     "remoteDir": "remoteDir", "args": "args", "token": "token"})
    if action in {"CreateSnapshot", "ListSnapshots"} and "resourceTags" in values:
        values["resourceTags"] = [_private_fields(tag, {"tagKey": "key", "tagValue": "value"})
                                  for tag in values["resourceTags"]]

    page_prefix = None
    if action in _NUMBERED:
        page_prefix = _numbered_page(action, options, values, endpoint)
    elif "items" in OPERATIONS[action]:
        if values.get("nextToken", UNSET) is None:
            del values["nextToken"]
    if action in _KEY_WRITES_BY_ID or action == "DescribeApiKey":
        # The service scopes these paths by immutable key ID. Check the returned identity separately.
        values.pop("teamId", None)

    locations = {"path": {}, "query": {}, "body": {}}
    layout = {wire: location for location, wire, _shape, _required in NATIVE[native]["parameters"].values()}
    for key, value in values.items():
        wire = _NATIVE_NAMES.get(key, key)
        if wire not in layout:
            raise PreviewUnsupportedError(action, "the current service cannot represent this parameter")
        locations[layout[wire]][wire] = value
    if not locations["body"] and supplied_body is UNSET:
        locations["body"] = UNSET
    return native, {**locations, "headers": options["headers"], "request_timeout": options["request_timeout"]}, page_prefix


def _check_key(record, expected_team, expected_id, metadata):
    if not isinstance(record, dict) or (expected_team is not None and "teamID" in record and record["teamID"] != expected_team):
        raise CloudResponseContractError("$.apiKey.teamID", metadata)
    if expected_id is not None and record.get("apiKeyID") != expected_id:
        raise CloudResponseContractError("$.apiKey.apiKeyID", metadata)


def _key_read_options(options):
    return {"path": {"apiKeyID": options["path"]["apiKeyId"]}, "query": {}, "body": UNSET,
            "headers": options["headers"], "request_timeout": options["request_timeout"]}


def _check_key_read(options, response):
    metadata, payload = native_payload("DescribeApiKey", response)
    expected_team = options["path"]["teamId"]
    record = payload.get("apiKey")
    _check_key(record, expected_team, options["path"]["apiKeyId"], metadata)
    if record.get("teamID") != expected_team:
        raise CloudResponseContractError("$.apiKey.teamID", metadata)


def _quota_memory(value, metadata):
    if value == -1:
        return -1
    # In particular, 1.5 GB of usage is 1536 MB. Never silently round a fractional result.
    mb = Decimal(str(value)) * 1024
    if not mb.is_finite() or mb < 0:
        raise CloudResponseContractError("$.memoryGB", metadata)
    return int(mb) if mb == mb.to_integral_value() else float(mb)


def _response_fields(value, shape, metadata):
    """Walk only documented output fields. Exclude old names and write-only material."""
    if value is None:
        return None
    ref = shape.get("$ref") or next((part["$ref"] for part in shape.get("allOf", []) if "$ref" in part), "")
    entity = ref.rsplit("/", 1)[-1]
    # Operation envelopes refine otherwise optional fields on their reusable resource model.
    identity_fields = [key for part in shape.get("allOf", ()) for key in part.get("required", ())]
    shape = _expanded(shape, "Target")
    if isinstance(value, list):
        return [_response_fields(record, shape.get("items", {}), metadata) for record in value]
    if not isinstance(value, dict):
        return value
    result = {}
    for key, child in shape.get("properties", {}).items():
        if child.get("writeOnly"):
            continue
        alias = _NAME_FIELDS.get(entity, key) if key == "name" else _NATIVE_NAMES.get(key, key)
        if key in ("qos", "teamQos") and key not in value:
            # The API names plan/teamPlan as their backing fields. Its two catalogs
            # do not define conversions for eco/std/pro/ent. Retain only shared literals.
            alias = "plan" if key == "qos" else "teamPlan"
            if value.get(alias) not in child["enum"]:
                continue
        source = value
        if entity == "E2BVolume" and key in ("role", "vpcConfig"):
            source = value.get("mountConfig", {})
        if not isinstance(source, dict) or alias not in source:
            continue
        field = source[alias]
        if entity in ("Quota", "QuotaUsage") and key == "memorySize" and field is not None:
            field = _quota_memory(field, metadata)
        result[key] = _response_fields(field, child, metadata)
    for identity in identity_fields:
        identifier = result.get(identity)
        if not isinstance(identifier, str) or not identifier.strip():
            raise CloudResponseContractError(f"$.{entity}.{identity}", metadata)
    return result


def _guard_scope(action, options, payload, metadata):
    path = options["path"]
    if "ApiKey" in action:
        if action == "ListApiKeys":
            for key in payload.get("apiKeys", []):
                _check_key(key, path.get("teamId"), None, metadata)
        elif action != "DeleteApiKey":
            _check_key(payload.get("apiKey"), path.get("teamId"), path.get("apiKeyId"), metadata)
    if "teamId" not in path:
        return
    for name in ("team", "volume", "snapshot", "quota"):
        record = payload.get(name)
        if isinstance(record, dict):
            team_key = "tagValue" if name == "quota" else "teamID"
            if team_key in record and record[team_key] != path["teamId"]:
                raise CloudResponseContractError(f"$.{name}.{team_key}", metadata)
            for identifier in ("volumeId", "snapshotId"):
                old_id = _NATIVE_NAMES[identifier]
                if identifier in path and old_id in record and record[old_id] != path[identifier]:
                    raise CloudResponseContractError(f"$.{name}.{old_id}", metadata)
    for name in ("snapshots", "volumes"):
        for record in payload.get(name, []):
            if "teamID" in record and record["teamID"] != path["teamId"]:
                raise CloudResponseContractError(f"$.{name}[].teamID", metadata)


def _finish(action, options, native, request, page_prefix, response):
    metadata, payload = native_payload(native, response)
    response_type, shape = next(iter(OPERATIONS[action]["responses"].values()))
    if OPERATIONS[action].get("api_version"):
        return _typed(getattr(models, response_type), payload, metadata, top_level=True)
    _guard_scope(action, options, payload, metadata)
    data = _response_fields(payload, shape, metadata)
    if "apiKey" in data:
        # Some older gateways put the verified key's network rules on its envelope.
        for name in ("ipWhitelist", "ipBlacklist"):
            if name not in data["apiKey"] and name in payload:
                data["apiKey"][name] = payload[name]
    receipt = {key: payload[key] for key in ("success", "httpStatusCode", "ipWhitelist", "ipBlacklist") if key in payload}
    if receipt:
        metadata = replace(metadata, envelope_fields=MappingProxyType(receipt))
    if page_prefix is not None:
        counters = {key: payload.get(key) for key in ("pageNumber", "pageSize", "total")}
        number, size, total = counters.values()
        items = data.get(_NUMBERED[action])
        if (not all(type(x) is int for x in (number, size, total))
                or number != request["query"].get("pageNumber", 1)
                or size != request["query"].get("pageSize", size)
                or size <= 0 or total < 0 or not isinstance(items, list)
                or len(items) > max(0, min(size, total - (number - 1) * size))):
            raise CloudResponseContractError("$.pagination", metadata)
        metadata = replace(metadata, envelope_fields=MappingProxyType({**receipt, **counters}))
        data["maxResults"] = size
        data.pop("nextToken", None)
        if number * size < total and number < _MAX_PAGE_NUMBER:
            data["nextToken"] = f"{page_prefix}{number + 1}"
    return preview_model(getattr(models, response_type), data, metadata)


def call(cls, action, options):
    transport = cls._client._transport
    native, request, page_prefix = _request_options(action, options, getattr(transport, "_endpoint", ""))
    if action in _KEY_WRITES_BY_ID and "teamId" in options["path"]:
        _check_key_read(options, transport.request("DescribeApiKey", **_key_read_options(options)))
    response = transport.request(native, **request)
    return _finish(action, options, native, request, page_prefix, response)


async def call_async(cls, action, options):
    transport = cls._client._transport
    native, request, page_prefix = _request_options(action, options, getattr(transport, "_endpoint", ""))
    if action in _KEY_WRITES_BY_ID and "teamId" in options["path"]:
        _check_key_read(options, await transport.request_async("DescribeApiKey", **_key_read_options(options)))
    response = await transport.request_async(native, **request)
    return _finish(action, options, native, request, page_prefix, response)
