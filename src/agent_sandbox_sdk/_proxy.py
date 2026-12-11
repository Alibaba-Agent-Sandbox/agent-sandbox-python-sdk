"""Scope custom forward-proxy headers to their HTTP intermediary."""
import httpx


def mark_forward_proxy_headers(proxy, address, headers):
    # HTTPS exchanges proxy headers on a distinct CONNECT. On plain HTTP a
    # conforming forwarder removes fields nominated by its Connection header.
    if (not isinstance(proxy, httpx.Proxy) or not proxy.headers or httpx.URL(address).scheme != "http"
            or proxy.url.scheme not in {"http", "https"}):
        return
    names = [name for name in proxy.headers if name not in {"connection", "proxy-authorization"}]
    if names:
        current = headers.get("Connection", "")
        headers["Connection"] = ", ".join(filter(None, [current, *names]))
