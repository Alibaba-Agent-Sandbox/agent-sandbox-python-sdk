"""Connection settings and HTTP clients for a single control origin."""
from __future__ import annotations

import ssl
from copy import copy
from logging import Logger
from threading import Lock
from typing import TypedDict

import httpx
from typing_extensions import Self, Unpack

from ._common import UNSET, UnsetType
from ._connection_options import _check_retries
from ._proxy import mark_forward_proxy_headers
from ._transport import _RESERVED_HEADERS, _endpoint_url, _headers
from ._version import __version__

__all__ = ["ApiClient", "ConnectionConfig"]


class ApiParams(TypedDict, total=False):
    """Control connection options shared by config views and instance metrics."""

    request_timeout: float | None
    retries: int | None
    headers: dict[str, str] | None
    api_headers: dict[str, str] | None
    api_key: str | None
    validate_api_key: bool | None
    domain: str | None
    api_url: str | None
    debug: bool | None
    proxy: str | httpx.URL | httpx.Proxy | None
    sandbox_url: str | None


class ConnectionConfig:
    """HTTP options for an explicit control origin, independent of any data plugin."""

    _integration: str | None = None

    @classmethod
    def set_integration(cls, integration: str | None) -> None:
        cls._integration = integration

    @classmethod
    def _user_agent(cls) -> str:
        agent = f"agent-sandbox-python-sdk/{__version__}"
        return f"{agent} {cls._integration}" if cls._integration else agent

    def __init__(
        self, domain: str | None = None, debug: bool | None = None, api_key: str | None = None,
        validate_api_key: bool | None = None, api_url: str | None = None, sandbox_url: str | None = None,
        request_timeout: float | None = None, headers: dict[str, str] | None = None,
        api_headers: dict[str, str] | None = None, proxy: str | httpx.URL | httpx.Proxy | None = None,
        logger: Logger | None = None, *, retries: int | None = None,
    ):
        self.api_url = api_url if api_url is not None else (f"https://api.{domain}" if domain else None)
        self.domain = domain
        self.api_key = api_key
        self.validate_api_key = validate_api_key
        self.debug = False if debug is None else debug
        self.sandbox_url = sandbox_url
        self.proxy = proxy
        self.logger = logger
        self.retries = 3 if retries is None else _check_retries(retries)
        self.request_timeout = 60.0 if request_timeout is None else request_timeout or None
        self.headers = {**(headers or {}), **(api_headers or {})}
        self._default_agent = "user-agent" not in httpx.Headers(self.headers)
        if self._default_agent:
            self.headers["User-Agent"] = self._user_agent()

    def get_request_timeout(self, request_timeout: float | None = None) -> float | None:
        return self.request_timeout if request_timeout is None else request_timeout or None

    def get_api_params(self, **opts: Unpack[ApiParams]) -> dict:
        """Compute request options without changing this configuration."""
        params = {key: getattr(self, key) for key in (
            "domain", "debug", "api_key", "validate_api_key", "api_url", "sandbox_url", "proxy", "retries",
        )}
        params.update({key: opts[key] for key in params if opts.get(key) is not None})
        headers = self.headers.copy()
        if self._default_agent:
            headers["User-Agent"] = self._user_agent()
        headers.update(opts.get("headers") or {})
        headers.update(opts.get("api_headers") or {})
        return dict(params, request_timeout=self.get_request_timeout(opts.get("request_timeout")),
                    headers=headers, logger=self.logger)


class _TransportRef(httpx.BaseTransport, httpx.AsyncBaseTransport):
    """HTTPX can close a view without closing a transport supplied by the caller."""

    def __init__(self, transport):
        self.transport = transport

    def handle_request(self, request):
        return self.transport.handle_request(request)

    async def handle_async_request(self, request):
        return await self.transport.handle_async_request(request)


class _BorrowedTransport(httpx.BaseTransport):
    def __init__(self, client: httpx.Client):
        self.client = copy(client)
        # Share its pool, mounts and hooks, while response cookies stay in this view.
        self.client.cookies = httpx.Cookies(client.cookies)

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        return self.client.send(request, stream=True, auth=None, follow_redirects=False)


class _BorrowedAsyncTransport(httpx.AsyncBaseTransport):
    def __init__(self, client: httpx.AsyncClient):
        self.client = copy(client)
        # Share its pool, mounts and hooks, while response cookies stay in this view.
        self.client.cookies = httpx.Cookies(client.cookies)

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        return await self.client.send(request, stream=True, auth=None, follow_redirects=False)


class ApiClient:
    """Configure one control origin. Clients provided through setters are borrowed."""

    def __init__(
        self, config: ConnectionConfig, transport: httpx.BaseTransport | httpx.AsyncBaseTransport | None = None,
        *, headers: dict[str, str] | None = None, cookies: dict[str, str] | None = None,
        timeout: httpx.Timeout | None | UnsetType = UNSET, verify_ssl: ssl.SSLContext | str | bool = True,
        follow_redirects: bool = False, raise_on_unexpected_status: bool = False,
    ):
        self._origin = _endpoint_url(config.api_url)
        self._sandbox_url = config.sandbox_url
        initial_headers = {**config.headers, **(headers or {})}
        if config.api_key:
            initial_headers["X-API-Key"] = config.api_key
        settings = dict(base_url=config.api_url, headers=httpx.Headers(initial_headers),
                        cookies=httpx.Cookies(cookies), verify=verify_ssl, follow_redirects=follow_redirects,
                        timeout=httpx.Timeout(config.request_timeout) if timeout is UNSET else timeout)
        proxy = config.proxy
        if transport is not None:
            settings["transport"] = _TransportRef(transport)
        elif proxy == "":
            settings["trust_env"] = False
            if verify_ssl is True:
                settings["verify"] = httpx.create_ssl_context(trust_env=True)
        elif proxy is not None:
            settings["proxy"] = proxy
        self.raise_on_unexpected_status = raise_on_unexpected_status
        self._logger = config.logger
        self._settings = {False: dict(settings), True: dict(settings)}
        self._settings[False]["event_hooks"] = {"request": [self._check_origin], "response": [self._observe]}
        self._settings[True]["event_hooks"] = {"request": [self._check_origin_async], "response": [self._observe_async]}
        self._clients: dict[bool, httpx.Client | httpx.AsyncClient] = {}
        self._borrowed: dict[bool, httpx.Client | httpx.AsyncClient] = {}
        self._owned: list[httpx.Client | httpx.AsyncClient] = []
        self._lock = Lock()

    def _check_origin(self, request: httpx.Request):
        if not self._matches(request.url):
            raise ValueError("request is outside this API client's configured origin")

    async def _check_origin_async(self, request: httpx.Request):
        self._check_origin(request)

    def _observe(self, response: httpx.Response):
        if self._logger is not None:
            self._logger.debug("%s %s returned HTTP %s", response.request.method,
                               response.request.url.host, response.status_code)

    async def _observe_async(self, response: httpx.Response):
        self._observe(response)

    def _view(self, *, headers=None, cookies=None, timeout=None):
        view = copy(self)
        view._settings = {}
        with self._lock:
            view._borrowed = self._borrowed.copy()
            for mode, original in self._settings.items():
                options = dict(original)
                client = self._clients.get(mode)
                source_headers = original["headers"] if client is None else client.headers
                source_cookies = original["cookies"] if client is None else client.cookies
                options["headers"] = httpx.Headers(source_headers)
                options["headers"].update(headers or {})
                options["cookies"] = httpx.Cookies(source_cookies)
                options["cookies"].update(cookies or {})
                options["timeout"] = timeout if timeout is not None else (
                    original["timeout"] if client is None else client.timeout)
                if mode in self._borrowed:
                    borrowed = self._borrowed[mode]
                    options["transport"] = (_BorrowedAsyncTransport(borrowed) if mode else _BorrowedTransport(borrowed))
                    options.pop("proxy", None)
                view._settings[mode] = options
        view._clients, view._owned, view._lock = {}, [], Lock()
        return view

    def with_headers(self, headers: dict[str, str]) -> Self:
        """Return a view with additional application headers."""
        _headers(headers)
        return self._view(headers=headers)

    def with_cookies(self, cookies: dict[str, str]) -> Self:
        """Return a view with additional cookies scoped to this control origin."""
        return self._view(cookies=cookies)

    def with_timeout(self, timeout: httpx.Timeout) -> Self:
        """Return a view with independent connect, read, write and pool limits."""
        return self._view(timeout=timeout)

    def _get(self, asynchronous):
        with self._lock:
            if asynchronous not in self._clients:
                factory = httpx.AsyncClient if asynchronous else httpx.Client
                settings = self._settings[asynchronous]
                client = factory(**settings)
                if (proxy := settings.get("proxy")) is not None:
                    def mark(request):
                        mark_forward_proxy_headers(proxy, request.url, request.headers)

                    async def mark_async(request):
                        mark(request)

                    client.event_hooks["request"].append(mark_async if asynchronous else mark)
                self._owned.append(client)
                self._clients[asynchronous] = client
            return self._clients[asynchronous]

    def get_httpx_client(self) -> httpx.Client:
        return self._get(False)

    def set_httpx_client(self, client: httpx.Client) -> Self:
        with self._lock:
            self._clients[False] = self._borrowed[False] = client
        return self

    def get_async_httpx_client(self) -> httpx.AsyncClient:
        return self._get(True)

    def set_async_httpx_client(self, async_client: httpx.AsyncClient) -> Self:
        with self._lock:
            self._clients[True] = self._borrowed[True] = async_client
        return self

    def close(self) -> None:
        """Close synchronous clients allocated by this object."""
        with self._lock:
            clients = [c for c in self._owned if isinstance(c, httpx.Client)]
            self._owned = [c for c in self._owned if isinstance(c, httpx.AsyncClient)]
        for client in clients:
            client.close()

    async def aclose(self) -> None:
        """Close asynchronous and synchronous clients allocated by this object."""
        self.close()
        with self._lock:
            clients, self._owned = self._owned, []
        for client in clients:
            await client.aclose()

    def _matches(self, url: httpx.URL) -> bool:
        return (url.scheme, url.host, url.port) == (self._origin.scheme, self._origin.host, self._origin.port)

    def _prepare(self, request: httpx.Request, timeout: float | None, *, asynchronous=False):
        if not self._matches(request.url):
            return None
        client = self._get(asynchronous)
        self._decorate(request, client, timeout)
        return client

    def _decorate(self, request, client, timeout):
        # A supplied client may already carry gateway or proxy authentication.
        # The SDK signs and authenticates this exact request for the selected endpoint.
        for key, value in client.headers.items():
            if (key not in request.headers and key not in _RESERVED_HEADERS
                    and not key.startswith(("x-acs-signature-", "x-acs-content-"))
                    and ("x-acs-action" in request.headers or not key.startswith(("x-acs-", "e2b-")))):
                request.headers.update(_headers({key: value}))
        client.cookies.set_cookie_header(request)
        limit = client.timeout if timeout is None else httpx.Timeout(timeout or None)
        request.extensions["timeout"] = limit.as_dict()
