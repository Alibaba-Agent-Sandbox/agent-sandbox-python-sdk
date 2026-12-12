"""Convert named business arguments to wire data and decode typed control results."""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from dataclasses import MISSING, fields
from datetime import datetime
from functools import lru_cache
import json
import posixpath
import re
from types import UnionType
from typing import Union, get_args, get_origin, get_type_hints
from uuid import UUID

import httpx
from e2b import InvalidArgumentException
from jsonschema import Draft7Validator, FormatChecker, validators
from rfc3986_validator import validate_rfc3986

from . import _models as models
from . import _native_schema
from ._common import UNSET
from ._model_base import ApiMetadata, CloudInfo
from ._pagination import AsyncCloudPaginator, CloudPaginator
from ._recipe import FinalTemplateRecipe
from ._schema_data import OPERATIONS, SCHEMAS, TARGET_INPUT_OVERRIDES, TARGET_OUTPUT_OVERRIDES
from ._template_sizes import Size, cpu_count, memory_mb


class CloudApiError(Exception):
    """A failed cloud operation. Service detail is available on explicit attributes."""

    def __init__(self, *, status_code=UNSET, code=UNSET, message="", request_id=UNSET,
                 headers=None, details=UNSET, access_denied_detail=UNSET, cause=None):
        self.status_code = status_code
        self.code = code
        self.message = message
        self.request_id = request_id
        self.headers = _public_headers(headers or {})
        self.header_values = _header_values(headers or {})
        self.details = details
        self.access_denied_detail = access_denied_detail
        self.cause = cause
        # A service message or validation detail can echo a secret from the request.
        super().__init__("Cloud API request failed" + (f" (HTTP {status_code})" if status_code is not UNSET else ""))


class CloudResponseContractError(CloudApiError):
    def __init__(self, field_path, metadata):
        self.field_path = field_path
        super().__init__(status_code=metadata.status_code, headers=metadata.headers, request_id=metadata.request_id)
        self.header_values = metadata.header_values
        self.message = f"The response does not match the API contract at {field_path}"
        self.args = (self.message,)


def _public_headers(headers):
    sensitive = ("auth", "token", "cookie", "signature", "credential", "secret", "api-key", "access-key")
    return {k: v for k, v in headers.items() if not any(word in k.lower() for word in sensitive)}


def _header_values(headers):
    public = _public_headers(headers)
    if isinstance(headers, httpx.Headers):
        return {key.lower(): headers.get_list(key) for key in public}
    return {key.lower(): [value] for key, value in public.items()}


def _service_error(status, headers, body, metadata):
    return CloudApiError(
        status_code=status,
        code=body.get("code", body.get("Code", UNSET)),
        message=body.get("message") or body.get("Message") or httpx.codes.get_reason_phrase(status),
        request_id=metadata.request_id, headers=headers,
        details=body.get("details", body.get("Details", UNSET)),
        access_denied_detail=body.get("accessDeniedDetail", body.get("AccessDeniedDetail", UNSET)),
    )


def _metadata(status, headers, payload):
    lower = {key.lower(): value for key, value in headers.items()}
    body = payload if isinstance(payload, Mapping) else {}
    ids = (body.get("requestId"), body.get("RequestId"), lower.get("x-acs-request-id"), lower.get("x-request-id"))
    request_id = next((value for value in ids if isinstance(value, str) and value.strip()), UNSET)
    return ApiMetadata(status_code=status, headers=_public_headers(headers), header_values=_header_values(headers), request_id=request_id)


@lru_cache(maxsize=1024)
def _snake(name):
    split = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", split).lower()


def _definitions(namespace, output):
    if namespace == "Native":
        if output:
            return _native_schema.SCHEMAS
        return {**_native_schema.SCHEMAS, **_native_schema.NATIVE_INPUT_OVERRIDES}
    definitions = SCHEMAS[namespace]
    if not output:
        return {**definitions, **TARGET_INPUT_OVERRIDES}
    # The service explicitly requires consumers to tolerate future output states.
    return {**definitions, **TARGET_OUTPUT_OVERRIDES, "SandboxState": {"type": "string"}}


def _expanded(shape, namespace):
    if "$ref" in shape:
        return _expanded(SCHEMAS[namespace][shape["$ref"].rsplit("/", 1)[-1]], namespace)
    if "allOf" in shape:
        # An input field can be an allOf wrapper around a VPC object. Use its
        # inherited property names when encoding; validation still uses the
        # original, unmodified branches.
        merged = {}
        properties = {}
        for part in [*shape["allOf"], {k: v for k, v in shape.items() if k != "allOf"}]:
            parent = _expanded(part, namespace)
            merged.update(parent)
            properties.update(parent.get("properties", {}))
        if properties:
            merged["properties"] = properties
        return merged
    for keyword in ("oneOf", "anyOf"):
        if keyword in shape:
            # Regular and layer template build inputs share field names but
            # permit different values. Resolve *names* here. The unmodified
            # schema still validates the actual branch, exclusions and nulls.
            branches = [_expanded(branch, namespace) for branch in shape[keyword] if branch != {"type": "null"}]
            if len(branches) == 1:
                return {**branches[0], **{k: v for k, v in shape.items() if k != keyword}}
            variants = {}
            for branch in [*branches, shape]:
                for name, child in branch.get("properties", {}).items():
                    choices = variants.setdefault(name, [])
                    if child not in choices:
                        choices.append(child)
            if variants:
                return {**shape, "properties": {name: choices[0] if len(choices) == 1 else {"anyOf": choices}
                                                for name, choices in variants.items()}}
    return shape


def _input(value, shape, namespace, path):
    """Map only declared business properties. Dictionary keys such as env vars stay literal."""
    shape = _expanded(shape, namespace)
    if shape.get("readOnly"):
        raise ValueError(f"{path} is read-only")
    if isinstance(value, (list, tuple)):
        return [_input(item, shape.get("items", {}), namespace, f"{path}[]") for item in value]
    if not isinstance(value, Mapping):
        return value
    props = shape.get("properties", {})
    names = {_snake(wire): wire for wire in props}
    extra = shape.get("additionalProperties")
    result = {}
    for name, item in value.items():
        if not isinstance(name, str):
            raise TypeError(f"{path} requires string keys")
        if item is UNSET:
            continue
        if name in props and name not in names:
            raise TypeError(f"{path} uses Python field names; expected {_snake(name)}")
        if props and name not in names and extra is None:
            # Structured SDK inputs accept their declared Python fields.
            # A map (env vars, metadata, hosts, headers) owns its literal keys.
            raise TypeError(f"{path} contains an undeclared field")
        wire = names.get(name, name)
        child = props.get(wire, extra if isinstance(extra, dict) else {})
        result[wire] = _input(item, child, namespace, f"{path}.{wire}" if wire in props else f"{path}.*")
    return result


_INPUT_FORMATS = FormatChecker(formats=())
_MAX_FLOAT32 = (2**24 - 1) * 2**104


@_INPUT_FORMATS.checks("uuid", raises=ValueError)
def _uuid(value):
    return not isinstance(value, str) or str(UUID(value)) == value.lower()


@_INPUT_FORMATS.checks("uri")
def _absolute_uri(value):
    if not isinstance(value, str):
        return True
    match = validate_rfc3986(value, rule="URI")
    # The upstream expression can end its match before a final line break.
    return match is not None and match.end() == len(value)


@_INPUT_FORMATS.checks("int32")
def _int32(value):
    return not isinstance(value, int) or -(2 ** 31) <= value < 2 ** 31


@_INPUT_FORMATS.checks("int64")
def _int64(value):
    return not isinstance(value, int) or -(2 ** 63) <= value < 2 ** 63


@_INPUT_FORMATS.checks("float")
def _float32(value):
    return not isinstance(value, (int, float)) or -_MAX_FLOAT32 <= value <= _MAX_FLOAT32


_InputValidator = validators.extend(
    Draft7Validator,
    type_checker=Draft7Validator.TYPE_CHECKER.redefine(
        "integer", lambda checker, value: isinstance(value, int) and not isinstance(value, bool)
    ),
)


@lru_cache(maxsize=350)
def _validator(action, position, native=False):
    op = (_native_schema.OPERATIONS if native else OPERATIONS)[action]
    output = isinstance(position, int)
    if output:
        shape = op["responses"][position][1]
    elif position == "body":
        shape = op["body"]
    else:
        props = {wire: field for loc, wire, field, _ in op["parameters"].values() if loc == position}
        required = [wire for loc, wire, _, req in op["parameters"].values() if loc == position and req]
        shape = {"type": "object", "properties": props, "required": required, "additionalProperties": False}
    schema = {**shape, "components": {"schemas": _definitions(op["namespace"], output)}}
    if output:
        return Draft7Validator(schema)
    return _InputValidator(schema, format_checker=_INPUT_FORMATS)


def _violation(action, position, data, native=False):
    error = next(_validator(action, position, native).iter_errors(data), None)
    if error is None:
        return None
    # Only properties named in the contract may appear in diagnostics. Map keys
    # belong to the caller, even when the same key is declared in another object.
    parts = iter(error.absolute_path)
    schema_path = iter(error.absolute_schema_path)
    path = "$"
    for step in schema_path:
        if step == "properties":
            name = next(schema_path)
            next(parts)
            path += "." + name
        elif step in ("additionalProperties", "patternProperties"):
            if step == "patternProperties":
                next(schema_path, None)
            if next(parts, None) is not None:
                path += ".*"
        elif step == "items":
            index = next(parts, None)
            if isinstance(index, int):
                path += f"[{index}]"
    if error.validator == "required" and isinstance(error.instance, dict):
        missing = next((name for name in error.validator_value if name not in error.instance), None)
        if missing is not None:
            path += "." + missing
    return path, error.validator


def _validate_sandbox_inputs(body):
    if body.get("onTimeout") == "pause_filesystem" and body.get("autoPauseMemory") is True:
        raise ValueError("auto_pause_memory=True conflicts with on_timeout='pause_filesystem'")
    timeout = body.get("timeout", 0)
    idle_timeout = body.get("idleTimeout")
    if timeout > 0 and idle_timeout is not None and idle_timeout >= max(60, timeout):
        raise ValueError("idle_timeout must be less than the normalized timeout")

    oauth = body.get("iam", {}).get("managedIdentity", {}).get("oauth", {})
    if len({"userAssertionRef", "jwt", "userId"} & oauth.keys()) > 1:
        raise ValueError("supply only one of jwt, user_assertion_ref and user_id")
    if ("authorizationState" in oauth) != ("callbackUrl" in oauth):
        raise ValueError("authorization_state and callback_url must be supplied together")

    targets = set()
    for mount in body.get("volumeMounts", ()):
        target = posixpath.normpath("/" + mount["path"].lstrip("/"))
        if target in {"/", "/bin", "/opt", "/var", "/dev"} or any(
            component.startswith(".") for component in target.split("/")
        ):
            raise ValueError("volume_mounts contains a reserved mount path")
        if target in targets:
            raise ValueError("volume_mounts must use distinct mount paths")
        targets.add(target)


def _validate_body_rules(action, body):
    # Requirements in the descriptions that can be decided from this request alone.
    if action in ("CreateSandbox", "UpdateSandbox"):
        _validate_sandbox_inputs(body)
    elif action == "AllocateSandboxL4Endpoint":
        if body["internalPort"] == 49983:
            raise ValueError("internal_port 49983 is reserved for sandbox management")
        if body.get("protocol", "tcp").lower() != "tcp":
            raise ValueError("protocol must be tcp (case-insensitive)")
    elif action == "UpdateApiKey" and body.get("ipWhitelist") and body.get("ipBlacklist"):
        raise ValueError("ip_whitelist and ip_blacklist cannot both be nonempty")
    elif action == "UpdateTeamQuota":
        if (body.get("cpu") == -1) != (body.get("memorySize") == -1):
            raise ValueError("clearing CPU and memory quota requires both cpu=-1 and memory_size=-1")
        rate = body.get("scalingCpuPerMinute")
        if rate is not None and rate < -1:
            raise ValueError("scaling_cpu_per_minute must be at least -1")


def _prepare(action, arguments):
    op = OPERATIONS[action]
    locations = {"path": {}, "query": {}, "body": {}}
    if any(location == "context" for location, *_ in op["parameters"].values()):
        locations["context"] = {}
    for python, (location, wire, shape, _) in op["parameters"].items():
        value = arguments[python]
        if value is UNSET:
            continue
        if action == "UpdateTeamQuota" and python == "cpu" and type(value) is float and value.is_integer():
            value = int(value)
        if action == "ListSandboxes" and python == "started_after" and isinstance(value, datetime):
            value = (value.astimezone() if value.utcoffset() is None else value).isoformat()
        if action == "CreateSandbox" and python == "mcp":
            # Preserve opaque MCP keys and values; reject non-JSON data before any identity lookup.
            if not isinstance(value, dict):
                raise TypeError("mcp must be a JSON object")
            json.dumps(value, allow_nan=False)
        if action == "CreateTemplate" and python == "build_config" and isinstance(value, FinalTemplateRecipe):
            if arguments.get("template_type") == "layer":
                raise InvalidArgumentException("A template recipe is supported only for a regular template")
            value = value._to_config()
        if action in ("GetMetricData", "GetResourceUsage") and python == "qos" and (
            "sandboxPlan" in locations[location] and value != locations[location]["sandboxPlan"]
        ):
            raise ValueError("qos and sandbox_plan specify different values")
        locations[location][wire] = _input(value, shape, op["namespace"], python)
    body = locations["body"]
    if "empty_body" in arguments:
        if not isinstance(arguments["empty_body"], bool):
            raise TypeError("empty_body must be bool")
        if arguments["empty_body"] and body:
            raise ValueError("empty_body=True cannot be combined with body fields")
    if not body and not (op["required_body"] or arguments.get("empty_body", False)):
        locations["body"] = UNSET
    for position, value in locations.items():
        if value is UNSET:
            continue
        failure = _violation(action, position, value)
        if failure:
            path, constraint = failure
            raise ValueError(f"{action}: {position} {path} violates {constraint}")
    if body:
        _validate_body_rules(action, body)
    if "context" in locations:
        # The Team key resolver uses this scope. It has no placeholder on the gateway URL.
        locations["path"].update(locations.pop("context"))
    return locations


@lru_cache
def _annotations(cls):
    annotations = get_type_hints(cls)
    return {f.name: annotations[f.name] for f in fields(cls) if f.name not in {"api_metadata", "extra_fields"}}


def _typed(typ, value, metadata, *, top_level=False):
    if value is None:
        return None
    origin = get_origin(typ)
    if origin in (Union, UnionType):
        # Model fields use unions for presence/null. Wire schema validation has already run.
        children = [t for t in get_args(typ) if t not in (type(UNSET), type(None))]
        if len(children) == 1:
            return _typed(children[0], value, metadata)
    if origin is list:
        (item_type,) = get_args(typ)
        return [_typed(item_type, item, metadata) for item in value]
    if origin is dict:
        _, item_type = get_args(typ)
        return {key: _typed(item_type, item, metadata) for key, item in value.items()}
    if not isinstance(typ, type) or not issubclass(typ, CloudInfo):
        return value
    wire_fields = models._WIRE_FIELDS[typ.__name__]
    if typ is models.OperationSuccessResult:
        return typ(api_metadata=metadata,
                   **{name: value[wire] for wire, name in wire_fields.items() if wire in value},
                   extra_fields={wire: deepcopy(item) for wire, item in value.items() if wire not in wire_fields})
    known = _annotations(typ)
    attrs, extra = {}, {}
    for wire, item in value.items():
        name = wire_fields.get(wire)
        if name is not None:
            attrs[name] = _typed(known[name], item, metadata)
        else:
            extra[wire] = deepcopy(item)
    if top_level and "request_id" in known and isinstance(metadata.request_id, str):
        attrs.setdefault("request_id", metadata.request_id)
    for field in fields(typ):
        if field.name in known and field.default is MISSING and field.name not in attrs:
            wire = next(w for w, name in wire_fields.items() if name == field.name)
            raise CloudResponseContractError(f"$.{wire}", metadata)
    return typ(api_metadata=metadata, extra_fields=extra, **attrs)


def native_payload(action, response):
    status, headers, payload = response
    regional = bool(OPERATIONS.get(action, {}).get("api_version"))
    op = (OPERATIONS if regional else _native_schema.OPERATIONS)[action]
    metadata = _metadata(status, headers, payload)
    obj = payload if isinstance(payload, Mapping) else {}
    code = obj.get("code", obj.get("Code", UNSET))
    success_code = op.get("success_code")
    # A created resource can be returned as 200 or 201 with the same representation.
    schema_status = 200 if status == 201 and status not in op["responses"] and action.startswith("Create") else status
    _, success_shape = op["responses"].get(schema_status, (None, None))
    envelope_fields = (success_shape or {}).get("properties", {})
    embedded_status = obj.get("httpStatusCode")
    refused = obj.get("success") is False or (type(embedded_status) is int and 400 <= embedded_status <= 599)
    bad_code = bool(success_code and code is not UNSET and code != success_code)
    if regional:
        refused = "success" in envelope_fields and refused
        bad_code = bad_code and isinstance(code, str) and bool(code)
    if not 200 <= status < 300 or refused or bad_code:
        raise _service_error(status, headers, obj, metadata)
    if schema_status not in op["responses"]:
        raise CloudResponseContractError("$.status", metadata)
    validation = payload
    if isinstance(payload, Mapping) and "requestId" in envelope_fields and isinstance(metadata.request_id, str):
        validation = {**payload, "requestId": metadata.request_id}
        if "requestId" in payload:
            payload = validation
    failure = _violation(action, schema_status, validation, native=not regional)
    if failure:
        raise CloudResponseContractError(failure[0], metadata)
    return metadata, payload


def validate_native_request(action, path, query, body):
    for position, value in (("path", path), ("query", query), ("body", body)):
        if value is UNSET:
            continue
        failure = _violation(action, position, value, native=True)
        if failure:
            field, constraint = failure
            raise ValueError(f"{action}: {position} {field} violates {constraint} on the current service")


@lru_cache(maxsize=None)
def _public_response_fields():
    # Reuse the public projection. All top-level adapter results are operation
    # envelopes or Sandbox resources. Nested types follow their declared refs.
    shapes = {
        model: shape for op in OPERATIONS.values()
        for model, shape in op["responses"].values() if model is not None
    }
    shapes.update(SandboxInfo={"$ref": "#/components/schemas/Sandbox"},
                  SandboxConnectionInfo={"$ref": "#/components/schemas/SandboxConnection"})
    return shapes


def _present_properties(shape):
    # HTTP 204 and the older envelopes cannot provide every declared field.
    # Validate present values (including null), retaining negative assertions
    # such as OpenAPI write-only fields. Dataclasses still enforce required
    # identities and objects except for the documented sparse-receipt fields.
    result = {k: v for k, v in shape.items() if k != "required"}
    if "properties" in shape:
        result["properties"] = {name: _present_properties(child) for name, child in shape["properties"].items()}
    for key in ("allOf", "anyOf", "oneOf"):
        if key in shape:
            result[key] = [_present_properties(child) for child in shape[key]]
    for key in ("items", "additionalProperties"):
        if isinstance(shape.get(key), dict):
            result[key] = _present_properties(shape[key])
    return result


@lru_cache(maxsize=None)
def _preview_validator(model):
    shape = _public_response_fields()[model.__name__]
    return Draft7Validator({**_present_properties(shape), "components": {"schemas": _preview_definitions()}})


@lru_cache(maxsize=1)
def _preview_definitions():
    return {key: _present_properties(shape) for key, shape in _definitions("Target", True).items()}


def preview_model(model, payload, metadata):
    if "request_id" in _annotations(model) and isinstance(metadata.request_id, str):
        payload = {**payload, "requestId": metadata.request_id}
    error = next(_preview_validator(model).iter_errors(payload), None)
    if error is not None:
        # Free-form map keys can include user-controlled data. Do not echo them.
        raise CloudResponseContractError("$." + (str(error.path[0]) if error.path else model.__name__), metadata)
    return _typed(model, payload, metadata, top_level=True)


def _arguments(client, action, arguments):
    timeout, headers = client._options(arguments["request_timeout"], arguments["api_headers"])
    options = {**_prepare(action, arguments), "request_timeout": timeout, "headers": headers}
    if action in ("CreateSandbox", "ConnectSandbox"):
        options["expected_envd_version"] = arguments.get("envd_version")
    if action == "ListSandboxes" and options["query"].get("resourceTags") == []:
        # An empty tag list leaves the existing Team-key list route unfiltered.
        del options["query"]["resourceTags"]
    if action in ("UpdateTemplate", "DeleteTemplate"):
        if not isinstance(arguments["physical_only"], bool):
            raise TypeError("physical_only must be bool")
        options["physical_only"] = arguments["physical_only"]
    if action == "CreateSandbox":
        cpu, memory = arguments.get("cpu", UNSET), arguments.get("memory_size", UNSET)
        if (cpu is UNSET) != (memory is UNSET):
            raise ValueError("cpu and memory_size must be supplied together")
        if cpu is not UNSET:
            if options["body"].keys() & {"snapshotId", "snapshotName"}:
                raise ValueError("snapshots preserve their original size; omit cpu and memory_size")
            options["size"] = Size(cpu_count(cpu), memory_mb(memory))
    return options


def _backend(client, action):
    if client._current_sandboxes.handles(action):
        return client._current_sandboxes
    from . import _preview_pop
    return _preview_pop


def invoke(cls, action, arguments):
    if action in ("CreateSandbox", "ConnectSandbox"):
        from ._connection_options import call_options
        with call_options(cls._client, arguments):
            return _invoke(cls, action, arguments)
    return _invoke(cls, action, arguments)


def _invoke(cls, action, arguments):
    options = _arguments(cls._client, action, arguments)
    try:
        from . import _profile_operations
        if _profile_operations.handles(action, options):
            return _profile_operations.call(cls, action, options, asynchronous=False)
        result = _backend(cls._client, action).call(cls, action, options)
        return result
    except httpx.TransportError as error:
        raise CloudApiError(message="Cloud request transport failed", cause=error) from None


async def invoke_async(cls, action, arguments):
    if action in ("CreateSandbox", "ConnectSandbox"):
        from ._connection_options import call_options
        with call_options(cls._client, arguments):
            return await _invoke_async(cls, action, arguments)
    return await _invoke_async(cls, action, arguments)


async def _invoke_async(cls, action, arguments):
    options = _arguments(cls._client, action, arguments)
    try:
        from . import _profile_operations
        if _profile_operations.handles(action, options):
            return await _profile_operations.call(cls, action, options, asynchronous=True)
        result = await _backend(cls._client, action).call_async(cls, action, options)
        return result
    except httpx.TransportError as error:
        raise CloudApiError(message="Cloud request transport failed", cause=error) from None


def paginator(cls, action, arguments, *, asynchronous):
    # Take an independent copy of the filters; mutating the original list/dict must not retarget a cursor.
    filters = {key: deepcopy(value) if value is not UNSET else UNSET
               for key, value in arguments.items() if key != "cls"}
    _prepare(action, filters)
    page_type, call = (AsyncCloudPaginator, invoke_async) if asynchronous else (CloudPaginator, invoke)
    reader = lambda values: call(cls, action, values)
    name = filters.get("template_name", UNSET)
    tags = filters.get("resource_tags", UNSET)
    if action == "ListSandboxes" and (name is not UNSET or filters.get("template_id", UNSET) is not UNSET
                                      or (tags is not UNSET and tags)):
        from ._sandbox_list import PreviewSandboxList
        reader = PreviewSandboxList(cls, filters, asynchronous).read
    return page_type(OPERATIONS[action]["items"], reader, filters)
