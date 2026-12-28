"""Read E2B-compatible instance samples from the hosted Team-key service."""
from __future__ import annotations

from datetime import datetime
import os
from typing import Optional, overload

from e2b import SandboxMetrics
from e2b.connection_config import ApiParams
from e2b.sandbox.utils import class_method_variant
from typing_extensions import Unpack

from ._client_options import _origin, gateway_endpoint
from ._metrics_http_client import read_metrics, read_metrics_async
from ._transport import _endpoint_url, _headers


def _routing(client):
    current = getattr(client, "_current_sandboxes", None)
    if current is not None:
        return current.endpoint, current._key, current._team_id
    return gateway_endpoint(client._transport._endpoint, None, None), None, None


def _matching_environment_key(url):
    key = os.getenv("E2B_API_KEY")
    endpoint = os.getenv("E2B_API_URL")
    if not endpoint and (domain := os.getenv("E2B_DOMAIN")):
        endpoint = "https://api." + domain
    if key and endpoint and _origin(_endpoint_url(endpoint)) == _origin(url):
        return key
    return None


def _options(client, instance, opts):
    base, key, team = _routing(client)
    supplied = opts.get("api_url")
    if not supplied and opts.get("domain"):
        supplied = "https://api." + opts["domain"]
    url = _endpoint_url(supplied) if supplied else base
    if url is None:
        raise ValueError("get_metrics requires the regional Team-key API URL or domain")
    same = _origin(url) == _origin(base)
    scope = None
    if instance is not None:
        scope = instance._binding.control_team_id or instance._binding.sandbox.team_id
    wrong_team = same and key and isinstance(scope, str) and scope != team
    chosen = opts.get("api_key")
    if not chosen and same and not wrong_team:
        chosen = key
    if not chosen and instance is None:
        chosen = _matching_environment_key(url)
    if not chosen and (not same or not isinstance(scope, str) or not scope or wrong_team):
        raise ValueError("get_metrics requires a Team API key for the selected endpoint")
    defaults = instance._binding.options if instance is not None else client._connection_defaults
    headers = dict(defaults.api_headers) if same else {}
    headers.update(_headers(opts.get("headers")))
    headers.update(_headers(opts.get("api_headers")))
    params = {**opts, "api_url": str(url).rstrip("/"), "api_key": chosen, "api_headers": headers}
    params.pop("headers", None)
    if same:
        params["_sdk_debug"] = defaults.debug
        if opts.get("retries") is None and defaults.retries_explicit:
            params["retries"] = defaults.retries
        for field in ("proxy", "request_timeout", "logger"):
            if params.get(field) is None and (value := getattr(defaults, field)) is not None:
                params[field] = value
    return params


def _bound_read(instance, start, end, opts):
    client = instance._client
    params = _options(client, instance, opts)
    if not params["api_key"]:
        keys = client._current_sandboxes._keys
        params["api_key"] = keys.get(instance.team_id, request_timeout=params.get("request_timeout"))
    return read_metrics(client, instance.sandbox_id, start, end, params)


async def _bound_read_async(instance, start, end, opts):
    client = instance._client
    params = _options(client, instance, opts)
    if not params["api_key"]:
        keys = client._current_sandboxes._keys
        params["api_key"] = await keys.get_async(instance.team_id, request_timeout=params.get("request_timeout"))
    return await read_metrics_async(client, instance.sandbox_id, start, end, params)


def _debug(opts):
    debug = opts.get("debug")
    return debug if debug is not None else os.getenv("E2B_DEBUG", "false").lower() == "true"


class SandboxMetricsMethods:
    @overload
    def get_metrics(self, start: Optional[datetime] = None, end: Optional[datetime] = None,
                    **opts: Unpack[ApiParams]) -> list[SandboxMetrics]: ...
    @overload
    @staticmethod
    def get_metrics(sandbox_id: str, start: Optional[datetime] = None, end: Optional[datetime] = None,
                    **opts: Unpack[ApiParams]) -> list[SandboxMetrics]: ...

    @class_method_variant("_metrics_by_id")
    def get_metrics(self, start: Optional[datetime] = None, end: Optional[datetime] = None,
                    **opts: Unpack[ApiParams]) -> list[SandboxMetrics]:
        if _debug(opts):
            return []
        return _bound_read(self, start, end, opts)

    @classmethod
    def _metrics_by_id(cls, sandbox_id: str, start=None, end=None, **opts):
        if _debug(opts):
            return []
        return read_metrics(cls._client, sandbox_id, start, end, _options(cls._client, None, opts))


class AsyncSandboxMetricsMethods:
    @overload
    async def get_metrics(self, start: Optional[datetime] = None, end: Optional[datetime] = None,
                          **opts: Unpack[ApiParams]) -> list[SandboxMetrics]: ...
    @overload
    @staticmethod
    async def get_metrics(sandbox_id: str, start: Optional[datetime] = None, end: Optional[datetime] = None,
                          **opts: Unpack[ApiParams]) -> list[SandboxMetrics]: ...

    @class_method_variant("_metrics_by_id")
    async def get_metrics(self, start: Optional[datetime] = None, end: Optional[datetime] = None,
                          **opts: Unpack[ApiParams]) -> list[SandboxMetrics]:
        if _debug(opts):
            return []
        return await _bound_read_async(self, start, end, opts)

    @classmethod
    async def _metrics_by_id(cls, sandbox_id: str, start=None, end=None, **opts):
        if _debug(opts):
            return []
        return await read_metrics_async(cls._client, sandbox_id, start, end, _options(cls._client, None, opts))
