"""Scope custom forward-proxy headers to their HTTP intermediary."""
import httpx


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
