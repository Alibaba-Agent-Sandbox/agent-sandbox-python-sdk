"""Use the bound HTTP client for same-origin E2B metrics requests."""
from contextlib import nullcontext
from dataclasses import fields
import json

import httpx
from e2b import ConnectionConfig, SandboxMetrics
from e2b.api import ApiClient, AsyncApiClient, api_exception_from_code
from e2b.api.client.api.sandboxes import get_sandboxes_sandbox_id_metrics as metrics
from e2b.api.client.models import Error
from e2b.api.client.types import UNSET
from e2b.exceptions import SandboxException, SandboxNotFoundException
from e2b.retry import AsyncRetryableTransport, RetryableTransport

from ._common import UNSET as SDK_UNSET
from ._control import _metadata
from ._connection_options import ConnectionOptions, http_options, log_response
from ._proxy import mark_forward_proxy_headers
from ._transport import _path_segment


class _MetricsTransport(httpx.BaseTransport, httpx.AsyncBaseTransport):
    """Forward authenticated requests through the client's selected pool and hooks."""

    def __init__(self, raw, proxy):
        self.raw = raw
        self.proxy = proxy

    def handle_request(self, request):
        mark_forward_proxy_headers(self.proxy, request.url, request.headers)
        return self.raw.send(request, stream=True, auth=None, follow_redirects=False)

    async def handle_async_request(self, request):
        mark_forward_proxy_headers(self.proxy, request.url, request.headers)
        return await self.raw.send(request, stream=True, auth=None, follow_redirects=False)


def _backfill_timestamp_unix(response):
    try:
        payload = response.json()
    except ValueError:
        return
    if isinstance(payload, list) and any(
        isinstance(item, dict) and "timestamp" in item and "timestampUnix" not in item
        for item in payload
    ):
        patched = [
            {**item, "timestampUnix": 0}
            if isinstance(item, dict) and "timestamp" in item and "timestampUnix" not in item
            else item
            for item in payload
        ]
        response._content = json.dumps(patched).encode()
        if hasattr(response, "_text"):
            delattr(response, "_text")


def _raise_metrics_error(sandbox_id, response):
    try:
        payload = response.json()
    except ValueError:
        payload = None
    body = payload if isinstance(payload, dict) else {}
    status = response.status_code
    meta = _metadata(status, response.headers, body)
    message = body.get("message", body.get("Message", response.reason_phrase))
    # Preserve the exception classes and not-found text used by existing E2B callers.
    if status == 404:
        error = SandboxNotFoundException(f"Sandbox {sandbox_id} not found")
    else:
        error = api_exception_from_code(status, message)
    error.status_code = status
    error.message = message
    error.request_id = meta.request_id
    error.headers = meta.headers
    error.header_values = meta.header_values
    error.raw_code = body.get("code", body.get("Code", SDK_UNSET))
    error.code = str(error.raw_code) if type(error.raw_code) in (int, float) else error.raw_code
    error.details = body.get("details", body.get("Details", SDK_UNSET))
    error.access_denied_detail = body.get("accessDeniedDetail", body.get("AccessDeniedDetail", SDK_UNSET))
    raise error


def _scoped_client(scope, params, sandbox_id, *, asynchronous):
    raw = None
    if scope is not None:
        raw = scope.get_async_httpx_client() if asynchronous else scope.get_httpx_client()
    params = params.copy()
    debug = params.pop("_sdk_debug", False)
    diagnostics = ConnectionOptions(debug=debug, logger=params.get("logger"))
    if debug:
        # The upstream logger includes the instance ID and query string.
        params["logger"] = None
    config = ConnectionConfig(**params)
    timeout = params.get("request_timeout")
    # Set the effective limits before E2B calculates its 429 retry deadline.
    limit = raw.timeout if raw is not None and timeout is None else httpx.Timeout(config.request_timeout)
    # Use the same HTTPX path handling as other gateway requests. The upstream
    # URL parser collapses percent-encoded dot segments before sending them.
    if raw is not None and config.proxy is None:
        pool = nullcontext()
        transport = _MetricsTransport(raw, None)
    else:
        factory = httpx.AsyncClient if asynchronous else httpx.Client
        pool = factory(**http_options(ConnectionOptions(proxy=config.proxy)))
        transport = _MetricsTransport(pool, config.proxy)

    def decorate(request):
        scope._decorate(request, raw, timeout)

    if asynchronous:
        async def decorate_async(request):
            decorate(request)

        api = AsyncApiClient(config, AsyncRetryableTransport(transport, config.retries), timeout=limit)
        client = api.get_async_httpx_client()
        if raw is not None:
            client.event_hooks["request"].append(decorate_async)
        if raw is not None and config.proxy is not None:
            async def receive(response):
                raw.cookies.extract_cookies(response)
            client.event_hooks["response"].append(receive)

        async def check_status(response):
            if debug:
                log_response(diagnostics, response)
            if not response.is_success:
                await response.aread()
                _raise_metrics_error(sandbox_id, response)
            elif response.status_code == 200:
                await response.aread()
                _backfill_timestamp_unix(response)

        client.event_hooks["response"].append(check_status)
        return api, client, pool

    api = ApiClient(config, RetryableTransport(transport, config.retries), timeout=limit)
    client = api.get_httpx_client()
    if raw is not None:
        client.event_hooks["request"].append(decorate)
    if raw is not None and config.proxy is not None:
        client.event_hooks["response"].append(raw.cookies.extract_cookies)

    def check_status(response):
        if debug:
            log_response(diagnostics, response)
        if not response.is_success:
            response.read()
            _raise_metrics_error(sandbox_id, response)
        elif response.status_code == 200:
            response.read()
            _backfill_timestamp_unix(response)

    client.event_hooks["response"].append(check_status)
    return api, client, pool


def _query(start, end):
    return {"start": int(start.timestamp()) if start else UNSET,
            "end": int(end.timestamp()) if end else UNSET}


def _samples(response):
    if response.parsed is None:
        return []
    if isinstance(response.parsed, Error):
        raise SandboxException(f"{response.parsed.message}: Request failed")
    return [SandboxMetrics(**{f.name: getattr(sample, f.name) for f in fields(SandboxMetrics)})
            for sample in response.parsed]


def _scope(owner, params):
    scope = owner._transport.api_client
    return scope if scope is not None and scope._matches(httpx.URL(params["api_url"])) else None


def read_metrics(owner, sandbox_id, start, end, params):
    scope = _scope(owner, params)
    api, client, pool = _scoped_client(scope, params, sandbox_id, asynchronous=False)
    with pool, client:
        result = metrics.sync_detailed(_path_segment(sandbox_id), client=api, **_query(start, end))
    return _samples(result)


async def read_metrics_async(owner, sandbox_id, start, end, params):
    scope = _scope(owner, params)
    api, client, pool = _scoped_client(scope, params, sandbox_id, asynchronous=True)
    async with pool, client:
        result = await metrics.asyncio_detailed(_path_segment(sandbox_id), client=api, **_query(start, end))
    return _samples(result)
