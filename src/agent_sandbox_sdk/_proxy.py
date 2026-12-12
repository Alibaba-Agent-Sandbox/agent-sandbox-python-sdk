"""Scope custom forward-proxy headers to their HTTP intermediary."""
from copy import copy

import httpx
from e2b.api import proxy_to_config
from pyqwest import Proxy
from e2b.api.client_async import get_transport as get_async_transport
from e2b.api.client_sync import get_transport


class _DirectConnection:
    """A pyqwest pool key that also bypasses environment proxy variables."""

    def to_pyqwest(self):
        # pyqwest requires an address for any explicit rule. Exclude DNS names and both IP families. This rule
        # never selects this address and suppresses its automatic proxy discovery.
        return Proxy("http://localhost", no_proxy="*,0.0.0.0/0,::/0")


DIRECT_CONNECTION = _DirectConnection()


def is_forward_proxy(proxy, address):
    return (isinstance(proxy, httpx.Proxy) and bool(proxy.headers) and httpx.URL(address).scheme == "http"
            and proxy.url.scheme in {"http", "https"})


def _mark(headers, names):
    if names:
        headers["Connection"] = ", ".join(filter(None, [headers.get("Connection", ""), *names]))


def mark_forward_proxy_headers(proxy, address, headers):
    # HTTPX chooses the application's value for overlapping ordinary headers.
    if is_forward_proxy(proxy, address):
        extra = [name for name in proxy.headers
                 if name not in {"connection", "proxy-authorization"} and name not in headers]
        _mark(headers, extra)


class ForwardProxyTransport(httpx.BaseTransport, httpx.AsyncBaseTransport):
    """Choose proxy-only fields from the final request after origin and view hooks."""

    def __init__(self, config):
        proxy_to_config(config.proxy)
        self.config = config

    def _config(self, request):
        prox = self.config.proxy
        headers = httpx.Headers(prox.headers)
        proxy_only = []
        for name in prox.headers:
            if name in {"connection", "proxy-authorization"}:
                continue
            if name in request.headers:
                # reqwest otherwise overrides the origin's explicit value with the proxy's.
                del headers[name]
            else:
                proxy_only.append(name)
        # pyqwest filters Connection on the application request. Set it on the
        # outgoing proxy hop, where a conforming forwarder removes these fields.
        _mark(headers, proxy_only)
        config = copy(self.config)
        config.proxy = httpx.Proxy(prox.url, auth=prox.auth, headers=headers)
        return config

    def handle_request(self, request):
        return get_transport(self._config(request)).handle_request(request)

    async def handle_async_request(self, request):
        return await get_async_transport(self._config(request)).handle_async_request(request)
