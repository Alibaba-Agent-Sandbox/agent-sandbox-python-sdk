"""Resource classes and instances bound to one cloud client."""

from __future__ import annotations

from dataclasses import replace
from functools import wraps
from inspect import Parameter, iscoroutinefunction, signature
from logging import Logger, getLogger
from threading import Lock
from typing import Generic, Optional, TypeVar

from alibabacloud_credentials.client import Client as CredentialClient
from typing_extensions import Self

from . import _resources as resources
from .api_client import ApiClient
from ._common import UNSET, UnsetType
from ._connection_options import ConnectionOptions, bound_control, active, reconnect
from ._control import CloudResponseContractError
from ._data import (
    AsyncSandboxData, SandboxData, _AsyncConnection, _RouteConflict, _SyncConnection, regional_envd_origin,
)
from ._metrics import _routing
from ._models import SandboxConnectionResult
from ._recipe import TemplateBuilder
from ._transport import Transport, _endpoint_url, _same_origin
from .data_plane import DataPlanePlugin, _Session


def _select_plane(method, owner):
    """Add the SDK-only option outside the generated cloud operation."""
    call = method.__get__(None, owner)

    def selected(data_plane):
        if data_plane is UNSET:
            return call
        target = _bound_sandbox(owner._client, data_plane, owner._asynchronous)
        return method.__get__(None, target)

    if iscoroutinefunction(call):
        @wraps(call)
        async def invoke(*args, data_plane=UNSET, **kwargs):
            return await selected(data_plane)(*args, **kwargs)
    else:
        @wraps(call)
        def invoke(*args, data_plane=UNSET, **kwargs):
            return selected(data_plane)(*args, **kwargs)

    sig = signature(call)
    invoke.__signature__ = sig.replace(parameters=[
        *sig.parameters.values(),
        Parameter("data_plane", Parameter.KEYWORD_ONLY, default=UNSET,
                  annotation=DataPlanePlugin | None | UnsetType),
    ])
    invoke.__annotations__ = {**call.__annotations__, "data_plane": DataPlanePlugin | None | UnsetType}
    return invoke


class _Create:
    def __init__(self, method):
        self.method = method

    def __get__(self, instance, owner):
        return _select_plane(self.method, owner)


class _InstanceOperation:
    """Use the same control operation with either an explicit or a bound identity."""

    def __init__(self, method: classmethod):
        self.method = method

    def __get__(self, instance, owner):
        call = self.method.__get__(None, owner)
        if instance is None:
            return _select_plane(self.method, owner) if call.__name__ == "connect" else call
        # A bound operation never accepts an override for the handle's identity.
        method_signature = signature(call)
        bound_signature = method_signature.replace(parameters=[
            p for p in method_signature.parameters.values()
            if p.name not in ("sandbox_id", "team_id")
        ])
        refresh = call.__name__ == "connect"
        release = call.__name__ == "kill"

        if iscoroutinefunction(call):
            @wraps(call)
            async def invoke(*args, **kwargs):
                bound_signature.bind(*args, **kwargs)
                previous = instance._binding
                with (reconnect if refresh else bound_control)(owner._client, previous.options):
                    result = await call(instance.sandbox_id, *args, team_id=instance.team_id, **kwargs)
                if refresh or release:
                    old = instance._transition(previous, result._binding if refresh else None)
                    try:
                        await instance._release_async(old)
                    except Exception:
                        # Never turn a confirmed remote write into a failed control call.
                        getLogger(__name__).warning("Local data cleanup failed after %s", call.__name__)
                return instance if refresh else result
        else:
            @wraps(call)
            def invoke(*args, **kwargs):
                bound_signature.bind(*args, **kwargs)
                previous = instance._binding
                with (reconnect if refresh else bound_control)(owner._client, previous.options):
                    result = call(instance.sandbox_id, *args, team_id=instance.team_id, **kwargs)
                if refresh or release:
                    old = instance._transition(previous, result._binding if refresh else None)
                    try:
                        instance._release(old)
                    except Exception:
                        # Never turn a confirmed remote write into a failed control call.
                        getLogger(__name__).warning("Local data cleanup failed after %s", call.__name__)
                return instance if refresh else result

        invoke.__signature__ = bound_signature
        return invoke


class _SandboxHandle:
    _plugin = UNSET
    _asynchronous = False

    def _bind_data(self, connection, **kwargs):
        # A target response can acquire its version during the initial health
        # read. Build the lazy session from the final verified connection.
        self._transition_lock = Lock()
        super()._bind_data(connection, **kwargs)
        if isinstance(self._plugin, DataPlanePlugin):
            factory = self._plugin.bind_async if self._asynchronous else self._plugin.bind
            self._binding = replace(self._binding, session=_Session(factory, self._binding, self._uses_envd))

    def _transition(self, previous=None, replacement=None):
        # Hold no lock across the control request or plugin cleanup. An older
        # reconnect must never revive a handle closed while it was in flight.
        with self._transition_lock:
            current = self._binding
            if replacement is not None:
                if current is not previous:
                    raise RuntimeError("Sandbox connection changed while reconnecting")
                self._binding = replacement
            else:
                self._binding = replace(current, native=None, api_url=None, direct_url=None, missing=("closed",))
            return current

    @staticmethod
    def _retire(binding):
        return binding.session.detach() if binding.session is not None else None

    def _release(self, binding):
        close = getattr(self._retire(binding), "close", None)
        if close is not None:
            close()

    async def _release_async(self, binding):
        data = self._retire(binding)
        aclose = getattr(data, "aclose", None)
        if aclose is not None:
            await aclose()
        elif (close := getattr(data, "close", None)) is not None:
            close()

    def __init__(
        self, *, connection: SandboxConnectionResult, envd_version: Optional[str] = None,
        envd_url: Optional[str] = None, envd_direct_url: Optional[str] = None,
        request_timeout: Optional[float] = None, api_headers: Optional[dict[str, str]] = None,
        proxy: Optional[str] = None, logger: Optional[Logger] = None,
    ) -> None:
        defaults = getattr(getattr(self, "_client", None), "_connection_defaults", ConnectionOptions())
        settings = defaults.override(locals())
        self._bind_data(connection, options=settings, envd_version=envd_version,
                        envd_url=envd_url, envd_direct_url=envd_direct_url)

    def with_options(
        self, *, api_url: Optional[str] = None, sandbox_url: Optional[str] = None,
        credential: Optional[CredentialClient] = None, request_timeout: Optional[float] = None,
        api_headers: Optional[dict[str, str]] = None, proxy: Optional[str] = None,
        retries: Optional[int] = None, logger: Optional[Logger] = None, debug: Optional[bool] = None,
    ) -> Self:
        """Apply client settings to this handle without another control request."""
        previous = self._binding
        if previous.missing == ("closed",):
            raise RuntimeError("Sandbox data connection is closed")
        view = self._client._view(locals(), previous.options)
        if not _same_origin(view._transport._endpoint, self._client._transport._endpoint):
            raise ValueError("use the destination client and sandbox ID to change the instance origin")
        handle_type = _bound_sandbox(view, self._plugin, self._asynchronous)
        result = handle_type.__new__(handle_type)
        origin, direct = previous.api_url, previous.direct_url
        confirmed = previous.port_route_confirmed
        if sandbox_url == "":
            origin = direct = regional_envd_origin(view._transport._endpoint, previous.sandbox)
            confirmed = origin is not None
        result._bind_data(
            previous.result, envd_url=origin, envd_direct_url=direct, port_route_confirmed=confirmed,
            envd_version=str(previous.version) if previous.version is not None else None,
            options=replace(view._connection_defaults,
                            envd_url=previous.options.envd_url if sandbox_url is None else None,
                            envd_direct_url=previous.options.envd_direct_url if sandbox_url is None else None,
                            envd_version=previous.options.envd_version),
        )
        return result

    @classmethod
    def _from_control_result(cls, result, *, team_id, sandbox_id=None):
        if result.sandbox.team_id != team_id:
            raise CloudResponseContractError("$.sandbox.teamId", result.api_metadata)
        if sandbox_id is not None and result.sandbox.sandbox_id != sandbox_id:
            raise CloudResponseContractError("$.sandbox.sandboxId", result.api_metadata)
        instance = cls.__new__(cls)
        origin = regional_envd_origin(cls._client._transport._endpoint, result.sandbox)
        version = result.sandbox.envd_version
        if not isinstance(version, str):
            version = None
        try:
            instance._bind_data(result, envd_version=version, envd_url=origin, envd_direct_url=origin,
                                port_route_confirmed=origin is not None)
        except (ValueError, TypeError) as cause:
            error = CloudResponseContractError("$.connection", result.api_metadata)
            if isinstance(cause, _RouteConflict):
                error.message = str(cause)
                error.args = (error.message,)
            error.sandbox_id = result.sandbox.sandbox_id
            raise error from None
        return instance


class _SyncHandle(_SandboxHandle):
    def close(self) -> None:
        """Release local resources only. The remote sandbox is unaffected."""
        self._release(self._transition())

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc) -> None:
        self.close()


class _AsyncHandle(_SandboxHandle):
    _asynchronous = True

    async def aclose(self) -> None:
        """Release local resources only. The remote sandbox is unaffected."""
        await self._release_async(self._transition())

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *exc) -> None:
        await self.aclose()


class Sandbox(_SyncHandle, SandboxData, resources.Sandbox):
    """Default synchronous handle, preserving the original E2B integration."""


class AsyncSandbox(_AsyncHandle, AsyncSandboxData, resources.AsyncSandbox):
    """Default asynchronous handle, preserving the original E2B integration."""


class ControlSandbox(_SyncHandle, _SyncConnection, resources.Sandbox):
    """Synchronous control operations without a data plugin."""


class AsyncControlSandbox(_AsyncHandle, _AsyncConnection, resources.AsyncSandbox):
    """Asynchronous control operations without a data plugin."""


for handle, controls in ((Sandbox, resources.Sandbox), (AsyncSandbox, resources.AsyncSandbox),
                         (ControlSandbox, resources.Sandbox), (AsyncControlSandbox, resources.AsyncSandbox)):
    handle.create = _Create(vars(controls)["create"])
    for operation in ("get_info", "update", "kill", "pause", "connect", "allocate_l4_endpoint"):
        setattr(handle, operation, _InstanceOperation(vars(controls)[operation]))


_T = TypeVar("_T")


class SandboxHandle(ControlSandbox, Generic[_T]):
    """Plugin authors subclass this handle and expose the desired data methods."""
    @property
    def data(self) -> _T:
        return self._binding.session.open()


class AsyncSandboxHandle(AsyncControlSandbox, Generic[_T]):
    """Plugin authors expose async operations from this handle's local client."""
    @property
    def data(self) -> _T:
        return self._binding.session.open()


def _bound_sandbox(client, plane, asynchronous):
    if plane is UNSET:
        base = AsyncSandbox if asynchronous else Sandbox
    elif plane is None:
        base = AsyncControlSandbox if asynchronous else ControlSandbox
    elif isinstance(plane, DataPlanePlugin):
        base = plane.asynchronous if asynchronous else plane.sync
    else:
        raise TypeError("data_plane must be one DataPlanePlugin or None")
    return type("AsyncSandbox" if asynchronous else "Sandbox", (base,), {
        "_client": client, "__module__": __name__, "_plugin": plane,
        "_uses_envd": plane is UNSET or (plane is not None and plane.uses_envd),
    })


class _Template(TemplateBuilder, resources.Template):
    pass


class _AsyncTemplate(TemplateBuilder, resources.AsyncTemplate):
    pass


class AgentSandbox:
    """Bind the SDK's resource classes to a POP endpoint and credential provider."""

    Sandbox: type[Sandbox]
    AsyncSandbox: type[AsyncSandbox]
    Template: type[_Template]
    AsyncTemplate: type[_AsyncTemplate]
    CustomDomain: type[resources.CustomDomain]
    AsyncCustomDomain: type[resources.AsyncCustomDomain]
    ResourceGroup: type[resources.ResourceGroup]
    AsyncResourceGroup: type[resources.AsyncResourceGroup]
    Metrics: type[resources.Metrics]
    AsyncMetrics: type[resources.AsyncMetrics]
    ResourceUsage: type[resources.ResourceUsage]
    AsyncResourceUsage: type[resources.AsyncResourceUsage]
    Team: type[resources.Team]
    AsyncTeam: type[resources.AsyncTeam]
    ApiKey: type[resources.ApiKey]
    AsyncApiKey: type[resources.AsyncApiKey]
    Quota: type[resources.Quota]
    AsyncQuota: type[resources.AsyncQuota]
    Volume: type[resources.Volume]
    AsyncVolume: type[resources.AsyncVolume]
    Snapshot: type[resources.Snapshot]
    AsyncSnapshot: type[resources.AsyncSnapshot]

    def __init__(
        self, *, endpoint: Optional[str] = None, api_url: Optional[str] = None,
        credential: Optional[CredentialClient] = None,
        request_timeout: Optional[float] = None,
        api_headers: Optional[dict[str, str]] = None, api_client: Optional[ApiClient] = None,
        proxy: Optional[str] = None, logger: Optional[Logger] = None, retries: Optional[int] = None,
        debug: bool = False, sandbox_url: Optional[str] = None,
        data_plane: DataPlanePlugin | None | UnsetType = UNSET,
    ) -> None:
        self._data_plane = data_plane
        if sandbox_url is None and api_client is not None:
            sandbox_url = api_client._sandbox_url
        self._connection_defaults = ConnectionOptions().override(locals())
        self._transport = Transport(endpoint, credential, api_url=api_url)
        self._transport.connection_options = self._connection_defaults
        self._transport.api_client = api_client
        self._request_timeout = request_timeout
        self._api_headers = dict(api_headers or {})
        if api_client is not None and not any(api_client._matches(url) for url in (self._transport._endpoint, _routing(self)) if url is not None):
            raise ValueError("api_client must use one of this SDK client's control origins")
        resource_classes = {**resources.RESOURCE_CLASSES, "Sandbox": Sandbox, "AsyncSandbox": AsyncSandbox,
                            "Template": _Template, "AsyncTemplate": _AsyncTemplate}
        for name, base in resource_classes.items():
            if name in ("Sandbox", "AsyncSandbox"):
                bound = _bound_sandbox(self, data_plane, name == "AsyncSandbox")
            else:
                bound = type(name, (base,), {"_client": self, "__module__": __name__})
            setattr(self, name, bound)

    def with_options(
        self, *, api_url: Optional[str] = None, sandbox_url: Optional[str] = None,
        credential: Optional[CredentialClient] = None, request_timeout: Optional[float] = None,
        api_headers: Optional[dict[str, str]] = None, proxy: Optional[str] = None,
        retries: Optional[int] = None, logger: Optional[Logger] = None, debug: Optional[bool] = None,
    ) -> AgentSandbox:
        """Create an independent client view. Omitted options inherit the current settings."""
        return self._view(locals(), self._connection_defaults)

    def _view(self, arguments, defaults):
        transport = self._transport
        endpoint = transport._endpoint if arguments["api_url"] is None else _endpoint_url(arguments["api_url"])
        credential = arguments["credential"]
        if credential is None:
            if not _same_origin(endpoint, transport._endpoint):
                raise ValueError("supply credential for the new POP origin")
            credential = transport._credential
        same = credential is transport._credential and _same_origin(endpoint, transport._endpoint)
        if not same:
            defaults = replace(defaults, api_headers={}, sandbox_url=None)
        settings = defaults.override(arguments)
        return type(self)(
            data_plane=self._data_plane, endpoint=str(endpoint), credential=credential, api_client=transport.api_client if same else None,
            sandbox_url=settings.sandbox_url, request_timeout=settings.request_timeout,
            api_headers=settings.api_headers, proxy=settings.proxy, logger=settings.logger,
            retries=settings.retries if settings.retries_explicit else None, debug=settings.debug,
        )

    def _options(self, request_timeout, api_headers):
        settings = active(self._connection_defaults)
        timeout = settings.request_timeout if request_timeout is None else request_timeout
        options = settings.override({"api_headers": api_headers})
        return timeout, dict(options.api_headers)
