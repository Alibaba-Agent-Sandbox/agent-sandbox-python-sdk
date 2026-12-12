"""Read E2B-compatible instance samples from the hosted Team-key service."""
from __future__ import annotations

from datetime import datetime
import logging
import os
import re
from typing import Optional, overload

from e2b import SandboxMetrics, TemplateException
from e2b.connection_config import ApiParams
from e2b.sandbox.utils import class_method_variant
from packaging.version import Version
from typing_extensions import Unpack

from ._metrics_http_client import read_metrics, read_metrics_async
from ._transport import _endpoint_url, _headers


def _routing(client):
    current = getattr(client, "_current_sandboxes", None)
    if current is not None:
        return current.endpoint, current._key, current._team_id
    pop = client._transport._endpoint
    region = re.fullmatch(r"sandbox\.([a-z0-9-]+)\.aliyuncs\.com", pop.host)
    if region and pop.scheme == "https" and pop.port is None:
        return _endpoint_url(f"https://api.{region[1]}.e2b.fc.aliyuncs.com"), None, None
    return None, None, None


def _same_origin(first, second):
    if first is None or second is None:
        return False
    return (first.scheme, first.host, first.port) == (second.scheme, second.host, second.port)


def _options(client, instance, opts):
    base, key, team = _routing(client)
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
    wrong_team_key = None
    if same and key and instance is not None:
        scope = instance._binding.control_team_id or instance._binding.sandbox.team_id
        if isinstance(scope, str) and scope != team:
            wrong_team_key, key = key, None
    chosen = opts.get("api_key")
    if not chosen and same:
        chosen = key
    if not chosen and ((env_url and _same_origin(_endpoint_url(env_url), url)) or (not env_url and same)):
        candidate = os.getenv("E2B_API_KEY")
        if candidate != wrong_team_key:
            chosen = candidate
    lookup_team = instance._binding.control_team_id if instance is not None else None
    if not chosen and (not same or not isinstance(lookup_team, str) or not lookup_team or wrong_team_key):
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
        keys = client._current_sandboxes._keys.for_client(client, read_only=True)
        params["api_key"] = keys.get(instance._binding.control_team_id, request_timeout=params.get("request_timeout"))
    return read_metrics(client, instance.sandbox_id, start, end, params)


async def _bound_read_async(instance, start, end, opts):
    client = instance._client
    params = _options(client, instance, opts)
    if not params["api_key"]:
        keys = client._current_sandboxes._keys.for_client(client, read_only=True)
        params["api_key"] = await keys.get_async(instance._binding.control_team_id, request_timeout=params.get("request_timeout"))
    return await read_metrics_async(client, instance.sandbox_id, start, end, params)


def _debug(opts):
    debug = opts.get("debug")
    return debug if debug is not None else os.getenv("E2B_DEBUG", "false").lower() == "true"


def _check_instance(instance):
    binding = instance._binding
    version = (binding.native._envd_version if binding.native is not None else
               binding.options.envd_version or getattr(binding.sandbox, "envd_version", None))
    if isinstance(version, str):
        version = Version(version)
    if not isinstance(version, Version):
        # The ID form can read historical samples without a runtime version.
        raise TemplateException("The instance has no confirmed envd version; query metrics by sandbox ID")
    if version < Version("0.1.5"):
        raise TemplateException("You need to update the template to use the new SDK.")
    if version < Version("0.2.4"):
        logging.getLogger(__name__).warning("This envd version does not provide disk metrics")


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
        _check_instance(self)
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
        _check_instance(self)
        if _debug(opts):
            return []
        return await _bound_read_async(self, start, end, opts)

    @classmethod
    async def _metrics_by_id(cls, sandbox_id: str, start=None, end=None, **opts):
        if _debug(opts):
            return []
        return await read_metrics_async(cls._client, sandbox_id, start, end, _options(cls._client, None, opts))
