"""Public Python data-plane contract. A binding factory only constructs a local client."""
from __future__ import annotations

import inspect
import re
import threading
from dataclasses import dataclass, field, replace
from ipaddress import ip_address
from logging import Logger
from typing import TYPE_CHECKING, Awaitable, Callable, Generic, Literal, Optional, TypeVar
from urllib.parse import urlsplit

from ._connection_options import ConnectionOptions
from ._models import SandboxConnectionResult

if TYPE_CHECKING:
    from .client import AsyncControlSandbox, ControlSandbox

_S = TypeVar("_S", bound="ControlSandbox", covariant=True)
_A = TypeVar("_A", bound="AsyncControlSandbox", covariant=True)


_REGIONAL_DOMAIN = re.compile(r"([a-z0-9-]+)\.(?:e2b\.fc|sandbox)\.aliyuncs\.com")


class DataConnectionUnavailable(Exception):
    """A control handle exists but lacks connection information for this operation."""

    def __init__(self, sandbox_id: str, missing_fields: tuple[str, ...]):
        self.sandbox_id = sandbox_id
        self.missing_fields = missing_fields
        detail = ("no confirmed domain for business ports" if missing_fields == ("port_route",)
                  else f"missing {', '.join(missing_fields)}")
        super().__init__(f"Sandbox {sandbox_id}: {detail}")


def _loopback(host: str) -> bool:
    if host == "localhost":
        return True
    try:
        return ip_address(host).is_loopback
    except ValueError:
        return False


def _origin(value: Optional[str], name: str) -> Optional[str]:
    """Accept an explicitly supplied service origin. Keep tokens out of validation errors."""
    if value is None:
        return None
    message = f"{name} must be an HTTPS origin (HTTP is also allowed on loopback)"
    if not isinstance(value, str) or not value.isascii() or not value.isprintable():
        raise ValueError(message)
    try:
        parsed = urlsplit(value)
        host = parsed.hostname
        parsed.port  # Validate the port before handing the URL to a second URL parser.
    except ValueError:
        raise ValueError(message) from None
    if (
        not host
        or not (parsed.scheme == "https" or (parsed.scheme == "http" and _loopback(host)))
        or parsed.username is not None
        or parsed.path not in ("", "/")
        or any(ch in value for ch in ("?", "#", "\\", " "))
    ):
        raise ValueError(message)
    return value.rstrip("/")


def _header_text(value: object) -> bool:
    return (
        isinstance(value, str) and bool(value) and value == value.strip()
        and value.isascii() and value.isprintable()
    )


_DNS_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", re.ASCII | re.IGNORECASE)


def _regional_domain(endpoint, sandbox) -> str | None:
    """Accept platform port routing only for the authenticated region or custom domain."""
    if endpoint.scheme != "https" or endpoint.port is not None or not _header_text(sandbox.domain):
        return None
    domain = sandbox.domain.lower()
    issued = _REGIONAL_DOMAIN.fullmatch(domain)
    official = False
    if issued:
        region = issued[1].removesuffix("-vpc")
        official = endpoint.host == f"sandbox.{region}.aliyuncs.com" or (
            issued[1].endswith("-vpc") and endpoint.host in (
                f"sandbox-vpc.{region}.aliyuncs.com", f"sandbox.{region}-vpc.aliyuncs.com",
            )
        )
    custom = "." in domain and endpoint.host == "api." + domain
    if not (official or custom):
        return None
    if not _DNS_LABEL.fullmatch(sandbox.sandbox_id) or len(sandbox.sandbox_id) > 57:
        return None
    return sandbox.domain


def _offline_domain(sandbox, origin: str | None) -> str | None:
    """An explicit local binding establishes a port route only for this instance."""
    if not origin or not _header_text(sandbox.domain) or not _DNS_LABEL.fullmatch(sandbox.sandbox_id):
        return None
    url = urlsplit(origin)
    if url.scheme != "https" or not url.hostname:
        return None
    label, _, domain = url.hostname.rstrip(".").partition(".")
    port, _, instance = label.partition("-")
    if not (len(port) <= 5 and port.isdecimal() and 1 <= int(port) <= 65535 and instance == sandbox.sandbox_id.lower()):
        return None
    host, _, suffix = sandbox.domain.lower().partition(":")
    if (domain == host.rstrip(".") and (suffix or "443") == str(url.port or 443)
            and all(_DNS_LABEL.fullmatch(part) for part in domain.split("."))):
        return sandbox.domain
    return None


def _host(sandbox_id: str, domain: str | None, port: int) -> str:
    if not domain:
        raise DataConnectionUnavailable(sandbox_id, ("port_route",))
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("port must be an integer in 1..65535")
    return f"{port}-{sandbox_id}.{domain}"


@dataclass(frozen=True, slots=True)
class DataConnection:
    """Connection snapshot. Only domain is trusted for generating port routes.

    An instance adapter may compare receipt_domain against its own explicit
    endpoints. No control client, API headers or RAM credentials are passed.
    """

    sandbox_id: str
    domain: str | None
    request_timeout: float | None
    traffic_access_token: str | None = field(default=None, repr=False)
    access_token: str | None = field(default=None, repr=False)
    receipt_domain: str | None = None
    sandbox_url: str | None = field(default=None, repr=False)
    service_version: str | None = None
    user_agent: str | None = None
    proxy: str | None = field(default=None, repr=False)
    logger: Logger | None = field(default=None, repr=False)
    retries: int = 0
    debug: bool = False

    def get_host(self, port: int) -> str:
        return _host(self.sandbox_id, self.domain, port)


@dataclass(frozen=True, slots=True, kw_only=True)
class DataPlanePlugin(Generic[_S, _A]):
    """A reusable pair of typed handles and local, per-connection constructors.

    Both factories are synchronous. The async factory constructs a client with
    asynchronous operations. Neither factory should perform remote I/O.
    Optional preparation runs after a successful remote create/connect and
    may refine service_version. It is skipped for offline bindings and views.
    By default a plugin receives a traffic credential for verified routes.
    Only an instance service should request access="instance".
    """

    sync: type[_S]
    asynchronous: type[_A]
    bind: Callable[[DataConnection], object]
    bind_async: Callable[[DataConnection], object]
    access: Literal["traffic", "instance"] = "traffic"
    trusted_origin: str | None = field(default=None, repr=False)
    prepare: Callable[[DataConnection], DataConnection] | None = None
    prepare_async: Callable[[DataConnection], Awaitable[DataConnection]] | None = None

    def __post_init__(self):
        from .client import AsyncSandboxHandle, SandboxHandle
        for cls, base, factory in (
            (self.sync, SandboxHandle, self.bind),
            (self.asynchronous, AsyncSandboxHandle, self.bind_async),
        ):
            if not isinstance(cls, type) or not issubclass(cls, base):
                raise TypeError(f"expected a subclass of {base.__name__}")
            if not callable(factory) or inspect.iscoroutinefunction(factory):
                raise TypeError("data factories must be synchronous local constructors")
            # Multiple inheritance can insert another class between the plugin
            # base and its control implementation. Compare resolved descriptors
            # without executing them or triggering a plugin property.
            metadata = {
                "__module__", "__doc__", "__dict__", "__weakref__", "__annotations__",
                "__orig_bases__", "__parameters__", "__slots__", "__classcell__",
                "__firstlineno__", "__static_attributes__", "__type_params__",
                "__annotate__", "__annotate_func__",
            }
            for name in sorted(set(dir(base)) - metadata):
                if inspect.getattr_static(cls, name) is not inspect.getattr_static(base, name):
                    raise TypeError(f"plugin overrides a Sandbox member: {name}")
        if self.access not in ("traffic", "instance"):
            raise ValueError("access must be 'traffic' or 'instance'")
        _origin(self.trusted_origin, "trusted_origin")
        if self.prepare is not None and (not callable(self.prepare) or inspect.iscoroutinefunction(self.prepare)):
            raise TypeError("prepare must be a synchronous function")
        if self.prepare_async is not None and not callable(self.prepare_async):
            raise TypeError("prepare_async must be callable")


_UNBOUND = object()


class _Session:
    """One lazy session per connection. Failed opens never cause a control retry."""

    def __init__(self, plugin, asynchronous, result, domain, settings, version):
        sandbox = result.sandbox
        instance = plugin.access == "instance"
        token = sandbox.access_token if instance else sandbox.traffic_access_token
        routed = domain or (instance and (settings.sandbox_url or plugin.trusted_origin))
        if not routed or not _header_text(sandbox.sandbox_id) or not _header_text(token):
            token = None
        self.connection = DataConnection(
            sandbox_id=sandbox.sandbox_id, domain=domain, request_timeout=settings.request_timeout,
            receipt_domain=sandbox.domain if instance and _header_text(sandbox.domain) else None,
            access_token=token if instance else None, traffic_access_token=None if instance else token,
            service_version=version, sandbox_url=settings.sandbox_url or None,
            user_agent=settings.api_headers.get("user-agent"), proxy=settings.proxy,
            logger=settings.logger, retries=settings.retries, debug=settings.debug,
        )
        self.factory = plugin.bind_async if asynchronous else plugin.bind
        self._guard = threading.Lock()
        self._value = _UNBOUND
        self._closed = False
        self.error: Exception | None = None

    def prepared(self, context: DataConnection, result: DataConnection) -> None:
        # Validate against the per-call context. Only the version survives preparation.
        if not isinstance(result, DataConnection) or replace(
            result, service_version=context.service_version
        ) != context:
            raise ValueError("plugin preparation changed connection settings")
        self.connection = replace(self.connection, service_version=result.service_version)

    def open(self):
        with self._guard:
            if self._closed:
                raise DataConnectionUnavailable(self.connection.sandbox_id, ("closed",))
            if self.error is not None:
                raise self.error
            if self._value is _UNBOUND:
                value = self.factory(self.connection)
                if inspect.isawaitable(value):
                    if inspect.iscoroutine(value):
                        value.close()
                    raise TypeError("data factories must return a client, not an awaitable")
                if value is None:
                    raise TypeError("a data factory must return a local client")
                self._value = value
            return self._value

    def detach(self):
        with self._guard:
            self._closed = True
            value, self._value = self._value, _UNBOUND
            return value

@dataclass(frozen=True, repr=False)
class _Binding:
    result: SandboxConnectionResult
    options: ConnectionOptions
    domain: str | None
    session: _Session | None
    offline: bool = False
    closed: bool = False

    @property
    def sandbox(self):
        return self.result.sandbox
