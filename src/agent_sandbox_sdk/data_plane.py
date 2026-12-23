"""Public Python data-plane contract. A binding factory only constructs a local client."""
from __future__ import annotations

import inspect
import threading
from dataclasses import dataclass, field
from logging import Logger
from typing import TYPE_CHECKING, Callable, Generic, TypeVar

from ._data import DataConnectionUnavailable, _header_text

if TYPE_CHECKING:
    from .client import AsyncControlSandbox, ControlSandbox

_S = TypeVar("_S", bound="ControlSandbox", covariant=True)
_A = TypeVar("_A", bound="AsyncControlSandbox", covariant=True)


@dataclass(frozen=True, slots=True)
class DataConnection:
    """One verified instance route. No cloud client, raw receipt or control headers."""

    sandbox_id: str
    domain: str | None
    request_timeout: float | None
    traffic_access_token: str | None = field(default=None, repr=False)
    envd_url: str | None = field(default=None, repr=False)
    envd_direct_url: str | None = field(default=None, repr=False)
    envd_version: str | None = None
    envd_access_token: str | None = field(default=None, repr=False)
    require_envd_auth: bool = True
    proxy: str | None = field(default=None, repr=False)
    logger: Logger | None = field(default=None, repr=False)
    retries: int = 0
    debug: bool = False

    def get_host(self, port: int) -> str:
        if not self.domain:
            raise DataConnectionUnavailable(self.sandbox_id, ("port_route",))
        if type(port) is not int or not 1 <= port <= 65535:
            raise ValueError("port must be an integer in 1..65535")
        return f"{port}-{self.sandbox_id}.{self.domain}"


@dataclass(frozen=True, slots=True, kw_only=True)
class DataPlanePlugin(Generic[_S, _A]):
    """A reusable pair of typed handles and local, per-connection constructors.

    Both factories are synchronous. The async factory constructs a client with
    asynchronous operations. Neither factory should perform remote I/O.
    """

    sync: type[_S]
    asynchronous: type[_A]
    bind: Callable[[DataConnection], object]
    bind_async: Callable[[DataConnection], object]
    uses_envd: bool = False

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
        if type(self.uses_envd) is not bool:
            raise TypeError("uses_envd must be a bool")


_UNBOUND = object()


class _Session:
    """One lazy session per connection. Failed opens never cause a control retry."""

    def __init__(self, factory, binding, uses_envd):
        sandbox = binding.sandbox
        settings = binding.options
        token = sandbox.access_token if uses_envd else sandbox.traffic_access_token
        domain = sandbox.domain if binding.port_route_confirmed else None
        self.connection = DataConnection(
            sandbox_id=sandbox.sandbox_id, domain=domain, request_timeout=settings.request_timeout,
            traffic_access_token=token if not uses_envd and domain and _header_text(token) else None,
            envd_url=binding.api_url if uses_envd else None,
            envd_direct_url=binding.direct_url if uses_envd else None,
            envd_version=str(binding.version) if uses_envd and binding.version else None,
            envd_access_token=token if uses_envd and (binding.api_url or binding.direct_url) and _header_text(token) else None,
            require_envd_auth=settings.require_envd_auth,
            proxy=settings.proxy, logger=settings.logger, retries=settings.retries, debug=settings.debug,
        )
        self.factory = factory
        self._guard = threading.Lock()
        self._value = _UNBOUND
        self._closed = False

    def open(self):
        with self._guard:
            if self._closed:
                raise DataConnectionUnavailable(self.connection.sandbox_id, ("closed",))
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
