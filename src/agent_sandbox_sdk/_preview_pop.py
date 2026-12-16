"""Translate the public resource contract to the current signed POP operations."""

from __future__ import annotations

from dataclasses import replace
from types import MappingProxyType

from . import _models as models
from ._common import UNSET
from ._control import _typed, CloudResponseContractError, _expanded, native_payload, preview_model
from ._native_schema import OPERATIONS as NATIVE
from ._schema_data import OPERATIONS
from ._transport import PreviewUnsupportedError


# These are wire spellings. Only use them for declared properties of the corresponding object.
_NATIVE_NAMES = {
    "teamId": "teamID", "userId": "userID", "groupId": "groupID",
    "resourceGroupId": "resourceGroupID", "sandboxId": "sandboxID", "qos": "plan",
    "snapshotId": "snapshotID", "volumeId": "volumeID", "sourceSandboxId": "sourceSandboxID",
    "accessPointId": "accessPointID", "agenticSpaceId": "agenticSpaceID", "fileSystemId": "fileSystemID",
    "agenticFsVolumeConfig": "agenticFSVolumeConfig", "juiceFsVolumeConfig": "juiceFSVolumeConfig",
    "baseUrl": "baseURL",
}
_NAME_FIELDS = {"E2BVolume": "volumeName", "JuiceFSVolumeConfig": "volumeName"}


def _private_fields(values, aliases):
    """Map one object level, preserving explicit empties and rejecting unknown names."""
    unknown = values.keys() - aliases.keys()
    if unknown:
        raise ValueError("The current service cannot represent a field in this input object")
    return {aliases[key]: value for key, value in values.items()}


def _storage_input(values, key, aliases):
    if key in values:
        values[key] = _private_fields(values[key], aliases)


def _request_options(action, options):
    if OPERATIONS[action].get("api_version"):
        return options
    supplied_body = options["body"]
    team = options["path"].get("teamId")
    if isinstance(team, str) and not team.strip():
        # A required path identity must not become an account-default body/query on an older route.
        raise ValueError("team_id must identify a Team")
    values = {**options["path"], **options["query"]}
    if supplied_body is not UNSET:
        values.update(supplied_body)
    if action in {"CreateVolume", "ListVolumes"} and "name" in values:
        values["volumeName"] = values.pop("name")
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

    if "items" in OPERATIONS[action] and values.get("nextToken", UNSET) is None:
        del values["nextToken"]

    locations = {"path": {}, "query": {}, "body": {}}
    layout = {wire: location for location, wire, _shape, _required in NATIVE[action]["parameters"].values()}
    for key, value in values.items():
        wire = _NATIVE_NAMES.get(key, key)
        if wire not in layout:
            raise PreviewUnsupportedError(action, "the current service cannot represent this parameter")
        locations[layout[wire]][wire] = value
    if not locations["body"] and supplied_body is UNSET:
        locations["body"] = UNSET
    return {**locations, "headers": options["headers"], "request_timeout": options["request_timeout"]}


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
        source = value
        if entity == "E2BVolume" and key in ("role", "vpcConfig"):
            source = value.get("mountConfig", {})
        if not isinstance(source, dict) or alias not in source:
            continue
        result[key] = _response_fields(source[alias], child, metadata)
    for identity in identity_fields:
        identifier = result.get(identity)
        if not isinstance(identifier, str) or not identifier.strip():
            raise CloudResponseContractError(f"$.{entity}.{identity}", metadata)
    return result


def _guard_scope(options, payload, metadata):
    path = options["path"]
    if "teamId" not in path:
        return
    for name in ("volume", "snapshot"):
        record = payload.get(name)
        if isinstance(record, dict):
            if "teamID" in record and record["teamID"] != path["teamId"]:
                raise CloudResponseContractError(f"$.{name}.teamID", metadata)
            for identifier in ("volumeId", "snapshotId"):
                old_id = _NATIVE_NAMES[identifier]
                if identifier in path and old_id in record and record[old_id] != path[identifier]:
                    raise CloudResponseContractError(f"$.{name}.{old_id}", metadata)
    for name in ("snapshots", "volumes"):
        for record in payload.get(name, []):
            if "teamID" in record and record["teamID"] != path["teamId"]:
                raise CloudResponseContractError(f"$.{name}[].teamID", metadata)


def _finish(action, options, response):
    metadata, payload = native_payload(action, response)
    response_type, shape = next(iter(OPERATIONS[action]["responses"].values()))
    if OPERATIONS[action].get("api_version"):
        return _typed(getattr(models, response_type), payload, metadata, top_level=True)
    _guard_scope(options, payload, metadata)
    data = _response_fields(payload, shape, metadata)
    receipt = {key: payload[key] for key in ("success", "httpStatusCode") if key in payload}
    if receipt:
        metadata = replace(metadata, envelope_fields=MappingProxyType(receipt))
    return preview_model(getattr(models, response_type), data, metadata)


def call(cls, action, options):
    transport = cls._client._transport
    request = _request_options(action, options)
    response = transport.request(action, **request)
    return _finish(action, options, response)


async def call_async(cls, action, options):
    transport = cls._client._transport
    request = _request_options(action, options)
    response = await transport.request_async(action, **request)
    return _finish(action, options, response)
