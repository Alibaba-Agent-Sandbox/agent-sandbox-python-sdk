"""Read E2B-compatible instance samples from the hosted Team-key service."""
from __future__ import annotations

from datetime import datetime
from functools import wraps
import os
import re
from typing import Optional, overload

from typing_extensions import Unpack

from .api_client import ApiParams
from ._metrics_http_client import SandboxMetrics as SandboxMetrics, read_metrics, read_metrics_async
from ._transport import _endpoint_url, _headers, _same_origin


def _routing(client):
    pop = client._transport._endpoint
    region = re.fullmatch(r"sandbox\.([a-z0-9-]+)\.aliyuncs\.com", pop.host)
    if region and not region[1].endswith("-vpc") and pop.scheme == "https" and pop.port is None:
        return _endpoint_url(f"https://api.{region[1]}.e2b.fc.aliyuncs.com")
    return None


def _options(client, instance, opts):
    base = _routing(client)
    env_url = os.getenv("E2B_API_URL")
    if not env_url and os.getenv("E2B_DOMAIN"):
        env_url = "https://api." + os.environ["E2B_DOMAIN"]
    supplied = opts.get("api_url")
    if not supplied and opts.get("domain"):
        supplied = "https://api." + opts["domain"]
    url = _endpoint_url(supplied) if supplied else base
    if url is None and env_url:
        url = _endpoint_url(env_url)
    if url is None:
        raise ValueError("get_metrics requires the regional Team-key API URL or domain")
    same = _same_origin(url, base)
    chosen = opts.get("api_key")
    if not chosen and ((env_url and _same_origin(_endpoint_url(env_url), url)) or (not env_url and same)):
        chosen = os.getenv("E2B_API_KEY")
    if not chosen:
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


def _debug(opts):
    debug = opts.get("debug")
    return debug if debug is not None else os.getenv("E2B_DEBUG", "false").lower() == "true"


class _MetricsMethod:
    """Dispatch by resource ID on the class or by the bound instance on a handle."""

    def __init__(self, method):
        self.method = method

    def __get__(self, instance, owner):
        if instance is not None:
            return self.method.__get__(instance, owner)

        @wraps(self.method)
        def by_id(*args, **kwargs):
            if args and isinstance(args[0], owner):
                return self.method(*args, **kwargs)
            return owner._metrics_by_id(*args, **kwargs)

        return by_id


class SandboxMetricsMethods:
    @overload
    def get_metrics(self, start: Optional[datetime] = None, end: Optional[datetime] = None,
                    **opts: Unpack[ApiParams]) -> list[SandboxMetrics]: ...
    @overload
    @staticmethod
    def get_metrics(sandbox_id: str, start: Optional[datetime] = None, end: Optional[datetime] = None,
                    **opts: Unpack[ApiParams]) -> list[SandboxMetrics]: ...

    @_MetricsMethod
    def get_metrics(self, start: Optional[datetime] = None, end: Optional[datetime] = None,
                    **opts: Unpack[ApiParams]) -> list[SandboxMetrics]:
        if _debug(opts):
            return []
        return read_metrics(self._client, self.sandbox_id, start, end, _options(self._client, self, opts))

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

    @_MetricsMethod
    async def get_metrics(self, start: Optional[datetime] = None, end: Optional[datetime] = None,
                          **opts: Unpack[ApiParams]) -> list[SandboxMetrics]:
        if _debug(opts):
            return []
        return await read_metrics_async(self._client, self.sandbox_id, start, end, _options(self._client, self, opts))

    @classmethod
    async def _metrics_by_id(cls, sandbox_id: str, start=None, end=None, **opts):
        if _debug(opts):
            return []
        return await read_metrics_async(cls._client, sandbox_id, start, end, _options(cls._client, None, opts))
