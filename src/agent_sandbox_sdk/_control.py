"""Convert named business arguments to wire data and decode typed control results."""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from dataclasses import fields, replace
from functools import lru_cache
import posixpath
import re
from types import MappingProxyType, UnionType
from typing import Union, get_args, get_origin, get_type_hints
from uuid import UUID

import httpx
from e2b import InvalidArgumentException
from jsonschema import Draft7Validator, FormatChecker, validators
from rfc3986_validator import validate_rfc3986

from . import _models as models
from ._common import UNSET
from ._model_base import ApiMetadata, CloudInfo
from ._pagination import AsyncCloudPaginator, CloudPaginator
from ._recipe import FinalTemplateRecipe, validate_template_build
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
        self.details = details
        self.access_denied_detail = access_denied_detail
        self.cause = cause
        # A service message or validation detail can echo a secret from the request.
        super().__init__("Cloud API request failed" + (f" (HTTP {status_code})" if status_code is not UNSET else ""))


class CloudResponseContractError(CloudApiError):
    def __init__(self, field_path, metadata):
        self.field_path = field_path
        super().__init__(status_code=metadata.status_code, headers=metadata.headers, request_id=metadata.request_id)
        self.message = f"The response does not match the API contract at {field_path}"
        self.args = (self.message,)


def _public_headers(headers):
    sensitive = ("auth", "token", "cookie", "signature", "credential", "secret", "api-key", "access-key")
    return {k: v for k, v in headers.items() if not any(word in k.lower() for word in sensitive)}


def _metadata(status, headers, payload):
    lower = {key.lower(): value for key, value in headers.items()}
    body = payload if isinstance(payload, Mapping) else {}
    ids = (body.get("requestId"), body.get("RequestId"), lower.get("x-acs-request-id"), lower.get("x-request-id"))
    request_id = next((value for value in ids if isinstance(value, str) and value.strip()), UNSET)
    return ApiMetadata(status_code=status, headers=_public_headers(headers), request_id=request_id)


@lru_cache(maxsize=1024)
def _snake(name):
    split = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", split).lower()


def _definitions(namespace, output):
    definitions = SCHEMAS[namespace]
    if not output:
        return {**definitions, **TARGET_INPUT_OVERRIDES}
    # The service explicitly requires consumers to tolerate future output states.
    return {**definitions, **TARGET_OUTPUT_OVERRIDES, "SandboxState": {"type": "string"}}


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
    return _InputValidator(schema, format_checker=_INPUT_FORMATS)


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


def _validate_sandbox_inputs(body):
    timeout = body.get("timeout", 0)
    idle_timeout = body.get("idleTimeout")
    if timeout > 0 and idle_timeout is not None and idle_timeout >= max(60, timeout):
        raise ValueError("idle_timeout must be less than the normalized timeout")

    oauth = body.get("iam", {}).get("managedIdentity", {}).get("oauth", {})
    if "userAssertionRef" in oauth and "userId" in oauth:
        raise ValueError("supply only one of user_assertion_ref and user_id")
    if ("authorizationState" in oauth) != ("callbackUrl" in oauth):
        raise ValueError("authorization_state and callback_url must be supplied together")

    metadata = body.get("metadata", {})
    if "fc.sandbox.id" in metadata:
        raise ValueError("pass the custom sandbox_id as a top-level parameter")
    if "layerTemplateMounts" in metadata:
        raise ValueError("pass layer_template_mounts as a top-level parameter")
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
    elif action in ("CreateTemplate", "UpdateTemplate"):
        validate_template_build(action, body)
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
    for python, (location, wire, shape, _) in op["parameters"].items():
        value = arguments[python]
        if value is UNSET:
            continue
        if action == "CreateTemplate" and python == "build_config" and isinstance(value, FinalTemplateRecipe):
            if arguments.get("template_type") == "layer":
                raise InvalidArgumentException("A template recipe is supported only for a regular template")
            value = value._to_config()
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
        attrs.setdefault("template_type", "default")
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
                if isinstance(sid, str) and re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?", sid):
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

    name = filters.get("template_name", UNSET)
    if action == "ListSandboxes" and name is not UNSET:
        if not isinstance(name, str) or not name:
            raise ValueError("template_name must be a nonempty string")
        if filters["template_id"] is not UNSET:
            raise ValueError("supply only one of template_name and template_id")
        read = _template_name_reader(cls, name, read, asynchronous)
    return page_type(OPERATIONS[action]["items"], read, filters)


def _template_name_reader(cls, name, read, asynchronous):
    from ._template_cursor import _TOKEN_PREFIX, _cursor, _read_cursor

    # Each paginator binds to the original identity, including after a failed instance request.
    resolved = None
    resource = cls._client.AsyncTemplate if asynchronous else cls._client.Template

    def lookup(values):
        return resource.list(team_id=values["team_id"], prefix=name,
                             request_timeout=values["request_timeout"], api_headers=values["api_headers"])

    def collect(rows, matches, team_id):
        for row in rows:
            if row.team_id is not UNSET and row.team_id != team_id:
                raise CloudResponseContractError("$.templates[].teamId", row.api_metadata)
            if row.name == name and row.template_type != "layer":
                if not isinstance(row.template_id, str) or not row.template_id:
                    raise CloudResponseContractError("$.templates[].templateId", row.api_metadata)
                matches.add(row.template_id)
                if len(matches) > 1:
                    raise ValueError("template_name matches multiple templates in the specified Team")

    def unique(matches):
        if not matches:
            raise ValueError("template_name did not match a visible template in the specified Team")
        return next(iter(matches))

    def resume(values):
        token = values["next_token"]
        if isinstance(token, str) and token.startswith(_TOKEN_PREFIX):
            anchor, token = _read_cursor(token, values["team_id"], name, "pop")
            return anchor, {**values, "next_token": token}
        return None, values

    def validate(item, values, anchor):
        if item.team_id != values["team_id"] or item.template_id != anchor or item.name != name or item.template_type == "layer":
            raise ValueError("next_token no longer identifies the requested template")
        return anchor

    def finish(page, team):
        if isinstance(page.next_token, str) and page.next_token:
            return replace(page, next_token=_cursor(team, name, resolved, "pop", page.next_token))
        return page

    def sync_page(values):
        nonlocal resolved
        anchor, values = resume(values)
        if resolved is None:
            if anchor is not None:
                receipt = resource.get_info(anchor, team_id=values["team_id"], request_timeout=values["request_timeout"],
                                            api_headers=values["api_headers"])
                resolved = validate(receipt.template, values, anchor)
            else:
                pages = lookup(values)
                matches = set()
                while pages.has_next:
                    collect(pages.next_items(), matches, values["team_id"])
                resolved = unique(matches)
        return finish(read({**values, "template_id": resolved}), values["team_id"])

    async def async_page(values):
        nonlocal resolved
        anchor, values = resume(values)
        if resolved is None:
            if anchor is not None:
                receipt = await resource.get_info(anchor, team_id=values["team_id"], request_timeout=values["request_timeout"],
                                                  api_headers=values["api_headers"])
                resolved = validate(receipt.template, values, anchor)
            else:
                pages = lookup(values)
                matches = set()
                while pages.has_next:
                    collect(await pages.next_items(), matches, values["team_id"])
                resolved = unique(matches)
        return finish(await read({**values, "template_id": resolved}), values["team_id"])

    return async_page if asynchronous else sync_page
