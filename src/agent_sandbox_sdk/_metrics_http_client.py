"""Use the bound HTTP client for same-origin E2B metrics requests."""
from dataclasses import fields

import httpx
from e2b import AsyncSandbox, ConnectionConfig, Sandbox, SandboxMetrics
from e2b.api import ApiClient, AsyncApiClient, handle_api_exception, proxy_to_config
from e2b.api.client.api.sandboxes import get_sandboxes_sandbox_id_metrics as metrics
from e2b.api.client.models import Error
from e2b.api.client.types import UNSET
from e2b.api.client_async import get_transport as get_async_transport
from e2b.api.client_sync import get_transport
from e2b.exceptions import SandboxException, SandboxNotFoundException
from e2b.retry import AsyncRetryableTransport, RetryableTransport

from ._proxy import mark_forward_proxy_headers


class _MetricsTransport(httpx.BaseTransport, httpx.AsyncBaseTransport):
    """Forward authenticated requests through the client's selected pool and hooks."""

    def __init__(self, raw):
        self.raw = raw

    def handle_request(self, request):
        return self.raw.send(request, stream=True, auth=None, follow_redirects=False)

    async def handle_async_request(self, request):
        return await self.raw.send(request, stream=True, auth=None, follow_redirects=False)


def _scoped_client(scope, params, *, asynchronous):
    raw = scope.get_async_httpx_client() if asynchronous else scope.get_httpx_client()
    config = ConnectionConfig(**params)
    timeout = params.get("request_timeout")
    # Set the effective limits before E2B calculates its 429 retry deadline.
    limit = raw.timeout if timeout is None else httpx.Timeout(config.request_timeout)
    transport = _MetricsTransport(raw)
    if config.proxy is not None:
        transport = get_async_transport(config) if asynchronous else get_transport(config)

    def decorate(request):
        scope._decorate(request, raw, timeout)

    if asynchronous:
        async def decorate_async(request):
            decorate(request)

        api = AsyncApiClient(config, AsyncRetryableTransport(transport, config.retries), timeout=limit)
        client = api.get_async_httpx_client()
        client.event_hooks["request"].append(decorate_async)
        if config.proxy is not None:
            async def receive(response):
                raw.cookies.extract_cookies(response)
            client.event_hooks["response"].append(receive)
        return api, client

    api = ApiClient(config, RetryableTransport(transport, config.retries), timeout=limit)
    client = api.get_httpx_client()
    client.event_hooks["request"].append(decorate)
    if config.proxy is not None:
        client.event_hooks["response"].append(raw.cookies.extract_cookies)
    return api, client


def _query(start, end):
    return {"start": int(start.timestamp()) if start else UNSET,
            "end": int(end.timestamp()) if end else UNSET}


def _samples(sandbox_id, response):
    if response.status_code == 404:
        raise SandboxNotFoundException(f"Sandbox {sandbox_id} not found")
    if response.status_code >= 300:
        raise handle_api_exception(response)
    if response.parsed is None:
        return []
    if isinstance(response.parsed, Error):
        raise SandboxException(f"{response.parsed.message}: Request failed")
    return [SandboxMetrics(**{f.name: getattr(sample, f.name) for f in fields(SandboxMetrics)})
            for sample in response.parsed]


def _proxy_options(params):
    if params.get("proxy") is None:
        return params
    proxy, address = params["proxy"], params["api_url"]
    proxy_to_config(proxy)
    if isinstance(proxy, httpx.Proxy) and proxy.url.scheme in {"http", "https"} and httpx.URL(address).scheme == "http" and proxy.headers:
        # pyqwest filters hop headers on the application request before passing
        # it to reqwest. Set Connection on the outgoing proxy hop itself.
        headers = httpx.Headers(proxy.headers)
        mark_forward_proxy_headers(proxy, address, headers)
        return {**params, "proxy": httpx.Proxy(proxy.url, auth=proxy.auth, headers=headers)}
    return params


def read_metrics(owner, sandbox_id, start, end, params):
    params = _proxy_options(params)
    scope = owner._transport.api_client
    if scope is None or not scope._matches(httpx.URL(params["api_url"])):
        return Sandbox.get_metrics(sandbox_id, start, end, **params)
    api, client = _scoped_client(scope, params, asynchronous=False)
    with client:
        result = metrics.sync_detailed(sandbox_id, client=api, **_query(start, end))
    return _samples(sandbox_id, result)


async def read_metrics_async(owner, sandbox_id, start, end, params):
    params = _proxy_options(params)
    scope = owner._transport.api_client
    if scope is None or not scope._matches(httpx.URL(params["api_url"])):
        return await AsyncSandbox.get_metrics(sandbox_id, start, end, **params)
    api, client = _scoped_client(scope, params, asynchronous=True)
    async with client:
        result = await metrics.asyncio_detailed(sandbox_id, client=api, **_query(start, end))
    return _samples(sandbox_id, result)
