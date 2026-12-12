"""Use the bound HTTP client for same-origin E2B metrics requests."""
from dataclasses import fields

import httpx
from e2b import ConnectionConfig, SandboxMetrics
from e2b.api import ApiClient, AsyncApiClient, api_exception_from_code
from e2b.api.client.api.sandboxes import get_sandboxes_sandbox_id_metrics as metrics
from e2b.api.client.models import Error
from e2b.api.client.types import UNSET
from e2b.api.client_async import get_transport as get_async_transport
from e2b.api.client_sync import get_transport
from e2b.exceptions import SandboxException, SandboxNotFoundException
from e2b.retry import AsyncRetryableTransport, RetryableTransport

from ._common import UNSET as SDK_UNSET
from ._control import _metadata
from ._connection_options import ConnectionOptions, log_response
from ._proxy import DIRECT_CONNECTION, ForwardProxyTransport, is_forward_proxy


class _MetricsTransport(httpx.BaseTransport, httpx.AsyncBaseTransport):
    """Forward authenticated requests through the client's selected pool and hooks."""

    def __init__(self, raw):
        self.raw = raw

    def handle_request(self, request):
        return self.raw.send(request, stream=True, auth=None, follow_redirects=False)

    async def handle_async_request(self, request):
        return await self.raw.send(request, stream=True, auth=None, follow_redirects=False)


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
    if config.proxy == "":
        from e2b.api import client_async, client_sync
        transport = (client_async if asynchronous else client_sync).get_httpx_transport(DIRECT_CONNECTION)
    elif is_forward_proxy(config.proxy, config.api_url):
        transport = ForwardProxyTransport(config)
    elif raw is None or config.proxy is not None:
        transport = get_async_transport(config) if asynchronous else get_transport(config)
    else:
        transport = _MetricsTransport(raw)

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

        client.event_hooks["response"].append(check_status)
        return api, client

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

    client.event_hooks["response"].append(check_status)
    return api, client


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
    api, client = _scoped_client(scope, params, sandbox_id, asynchronous=False)
    with client:
        result = metrics.sync_detailed(sandbox_id, client=api, **_query(start, end))
    return _samples(result)


async def read_metrics_async(owner, sandbox_id, start, end, params):
    scope = _scope(owner, params)
    api, client = _scoped_client(scope, params, sandbox_id, asynchronous=True)
    async with client:
        result = await metrics.asyncio_detailed(sandbox_id, client=api, **_query(start, end))
    return _samples(result)
