"""Convert named business arguments to wire data and decode typed control results."""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from dataclasses import fields, replace
from functools import lru_cache
import re
from types import MappingProxyType, UnionType
from typing import Union, get_args, get_origin, get_type_hints

import httpx
from jsonschema import Draft7Validator, validators

from . import _models as models
from ._common import UNSET
from ._model_base import ApiMetadata, CloudInfo
from ._pagination import AsyncCloudPaginator, CloudPaginator
from ._recipe import FinalTemplateRecipe
from ._schema_data import OPERATIONS, SCHEMAS, TARGET_INPUT_OVERRIDES, TARGET_OUTPUT_OVERRIDES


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


def _metadata(status, headers, payload):
    values = _header_values(headers)
    body = payload if isinstance(payload, Mapping) else {}
    ids = (body.get("requestId"), body.get("RequestId"), values.get("x-acs-request-id", [None])[0],
           values.get("x-request-id", [None])[0])
    request_id = next((value for value in ids if isinstance(value, str) and value.strip()), UNSET)
    return ApiMetadata(status_code=status, headers=_public_headers(headers), header_values=values, request_id=request_id)


@lru_cache(maxsize=1024)
def _snake(name):
    split = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", split).lower()


def _definitions(namespace, output):
    definitions = SCHEMAS[namespace]
    if not output:
        return {**definitions, **TARGET_INPUT_OVERRIDES}
    return {**definitions, **TARGET_OUTPUT_OVERRIDES}


def _expanded(shape, definitions):
    if "$ref" in shape:
        return _expanded(definitions[shape["$ref"].rsplit("/", 1)[-1]], definitions)
    if "allOf" in shape:
        # An input field can be an allOf wrapper around a VPC object. Use its
        # inherited property names when encoding; validation still uses the
        # original, unmodified branches.
        merged = {}
        properties = {}
        for part in [*shape["allOf"], {k: v for k, v in shape.items() if k != "allOf"}]:
            parent = _expanded(part, definitions)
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
            branches = [_expanded(branch, definitions) for branch in shape[keyword] if branch != {"type": "null"}]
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
    shape = _expanded(shape, SCHEMAS[namespace])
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


_InputValidator = validators.extend(
    Draft7Validator,
    type_checker=Draft7Validator.TYPE_CHECKER.redefine(
        "integer", lambda checker, value: isinstance(value, int) and not isinstance(value, bool)
    ),
)


@lru_cache(maxsize=350)
def _validator(action, position):
    op = OPERATIONS[action]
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
    return _InputValidator(schema)


def _violation(action, position, data):
    error = next(_validator(action, position).iter_errors(data), None)
    if error is None:
        return None
    # Report a field and rule, never interpolate the validation library's raw input message.
    path = list(error.absolute_path)
    if error.validator == "required" and isinstance(error.instance, dict):
        missing = [name for name in error.validator_value if name not in error.instance]
        path.extend(missing[:1])
    return "$" + "".join(f"[{part}]" if isinstance(part, int) else f".{part}" for part in path), error.validator


def _prepare(action, arguments):
    op = OPERATIONS[action]
    locations = {"path": {}, "query": {}, "body": {}}
    for python, (location, wire, shape, _) in op["parameters"].items():
        value = arguments[python]
        if value is UNSET:
            continue
        if action == "CreateTemplate" and python == "build_config" and isinstance(value, FinalTemplateRecipe):
            value = value._to_config()
        locations[location][wire] = _input(value, shape, op["namespace"], python)
    body = locations["body"]
    if not body and not op["required_body"]:
        locations["body"] = UNSET
    for position, value in locations.items():
        if value is UNSET:
            continue
        failure = _violation(action, position, value)
        if failure:
            path, constraint = failure
            raise ValueError(f"{action}: {position} {path} violates {constraint}")
    return locations


def _readonly(value):
    if isinstance(value, dict):
        return MappingProxyType({key: _readonly(child) for key, child in value.items()})
    if isinstance(value, list):
        return tuple(_readonly(child) for child in value)
    return value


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
    if typ is models.TemplateInfo:
        if not attrs.get("template_type"):
            attrs["template_type"] = "default"
    if top_level and "request_id" in known and isinstance(metadata.request_id, str):
        attrs.setdefault("request_id", metadata.request_id)
    return typ(api_metadata=metadata, extra_fields=extra, **attrs)


def _result(action, response):
    status, headers, payload = response
    op = OPERATIONS[action]
    metadata = _metadata(status, headers, payload)
    obj = payload if isinstance(payload, Mapping) else {}
    embedded_status = obj.get("httpStatusCode")
    code = obj.get("code", obj.get("Code", UNSET))
    success_code = op.get("success_code")
    regional_failure = False
    if success_code:
        regional_failure = isinstance(code, str) and bool(code) and code != success_code
        success_fields = op["responses"][200][1].get("properties", {})
        if "success" in success_fields:
            regional_failure |= obj.get("success") is False or (type(embedded_status) is int and 400 <= embedded_status <= 599)
    if not 200 <= status < 300 or regional_failure:
        raise CloudApiError(status_code=status, code=code,
                            message=obj.get("message", obj.get("Message", "")),
                            request_id=metadata.request_id, headers=headers, details=obj.get("details", obj.get("Details", UNSET)),
                            access_denied_detail=obj.get("accessDeniedDetail", obj.get("AccessDeniedDetail", UNSET)))
    schema_status = status
    if status == 201 and 201 not in op["responses"] and (action.startswith("Create") or action == "ConnectSandbox"):
        # A gateway can return the same resource or connection representation with HTTP Created.
        schema_status = 200
    if schema_status not in op["responses"]:
        raise CloudResponseContractError("$.status", metadata)
    if op.get("items") and isinstance(payload, Mapping) and payload.get("nextToken", UNSET) is None:
        # A null cursor supplies no continuation; numeric page signals remain intact.
        payload = {key: value for key, value in payload.items() if key != "nextToken"}
    validation_payload = payload
    if isinstance(payload, Mapping):
        shape = _expanded(op["responses"][schema_status][1], _definitions(op["namespace"], output=True))
        declared = shape.get("properties", {})
        if "requestId" in declared and isinstance(metadata.request_id, str):
            payload = {**payload, "requestId": metadata.request_id}
            validation_payload = payload
        receipt = {key: payload[key] for key in ("success", "httpStatusCode", "ipWhitelist", "ipBlacklist") if key in payload}
        if receipt:
            metadata = replace(metadata, envelope_fields=_readonly(receipt))
            validation_payload = {key: value for key, value in payload.items() if key not in receipt or key in declared}
    failure = _violation(action, schema_status, validation_payload)
    if failure:
        raise CloudResponseContractError(failure[0], metadata)
    model = getattr(models, op["responses"][schema_status][0])
    result = _typed(model, payload, metadata, top_level=True)
    if "project" in op:
        member = op["project"]
        outer = {wire: value for wire, value in payload.items() if wire != member}
        metadata = replace(metadata, envelope_fields=_readonly(outer))
        return replace(getattr(result, _snake(member)), api_metadata=metadata)
    return result


def _control_result(action, response, arguments):
    try:
        return _result(action, response)
    except CloudResponseContractError as error:
        if action == "CreateSandbox" and 200 <= response[0] < 300 and isinstance(response[2], Mapping):
            row = response[2].get("sandbox")
            if isinstance(row, Mapping) and row.get("teamId") == arguments["team_id"]:
                sid = row.get("sandboxId")
                if isinstance(sid, str) and sid:
                    if arguments.get("sandbox_id", UNSET) in (UNSET, sid):
                        error.sandbox_id = sid
        raise


def _arguments(client, action, arguments):
    timeout, headers = client._options(arguments["request_timeout"], arguments["api_headers"])
    return {**_prepare(action, arguments), "request_timeout": timeout, "headers": headers}


_SANDBOX_CONNECTION_ACTIONS = {"CreateSandbox", "ConnectSandbox"}


def _sandbox_handle(cls, arguments, result):
    sandbox_id = arguments.get("sandbox_id", UNSET)
    return cls._from_control_result(result, team_id=arguments["team_id"],
                                    sandbox_id=None if sandbox_id is UNSET else sandbox_id)


def invoke(cls, action, arguments):
    if action in ("CreateSandbox", "ConnectSandbox"):
        from ._connection_options import call_options
        with call_options(cls._client, arguments):
            return _invoke(cls, action, arguments)
    return _invoke(cls, action, arguments)


def _invoke(cls, action, arguments):
    client = cls._client
    options = _arguments(client, action, arguments)
    try:
        if action == "CreateSandbox":
            from ._template_selection import selection
            pending = selection(arguments, options)
            response = None
            while True:
                try:
                    read_action, read_options = pending.send(response)
                except StopIteration as selected:
                    options = selected.value
                    break
                response = _result(read_action, client._transport.request(read_action, **read_options))
        response = client._transport.request(action, **options)
    except httpx.TransportError as error:
        raise CloudApiError(message="Cloud request transport failed", cause=error) from None
    result = _control_result(action, response, arguments)
    if action in _SANDBOX_CONNECTION_ACTIONS:
        sandbox = _sandbox_handle(cls, arguments, result)
        sandbox._discover_envd_version(options["request_timeout"])
        return sandbox
    return result


async def invoke_async(cls, action, arguments):
    if action in ("CreateSandbox", "ConnectSandbox"):
        from ._connection_options import call_options
        with call_options(cls._client, arguments):
            return await _invoke_async(cls, action, arguments)
    return await _invoke_async(cls, action, arguments)


async def _invoke_async(cls, action, arguments):
    client = cls._client
    options = _arguments(client, action, arguments)
    try:
        if action == "CreateSandbox":
            from ._template_selection import selection
            pending = selection(arguments, options)
            response = None
            while True:
                try:
                    read_action, read_options = pending.send(response)
                except StopIteration as selected:
                    options = selected.value
                    break
                response = _result(read_action, await client._transport.request_async(read_action, **read_options))
        response = await client._transport.request_async(action, **options)
    except httpx.TransportError as error:
        raise CloudApiError(message="Cloud request transport failed", cause=error) from None
    result = _control_result(action, response, arguments)
    if action in _SANDBOX_CONNECTION_ACTIONS:
        sandbox = _sandbox_handle(cls, arguments, result)
        await sandbox._discover_envd_version(options["request_timeout"])
        return sandbox
    return result


def paginator(cls, action, arguments, *, asynchronous):
    # Take an independent copy of the filters; mutating the original list/dict must not retarget a cursor.
    filters = {key: deepcopy(value) if value is not UNSET else UNSET
               for key, value in arguments.items() if key != "cls"}
    _prepare(action, filters)
    page_type, call = (AsyncCloudPaginator, invoke_async) if asynchronous else (CloudPaginator, invoke)
    def read(values):
        return call(cls, action, values)

    return page_type(OPERATIONS[action]["items"], read, filters)
