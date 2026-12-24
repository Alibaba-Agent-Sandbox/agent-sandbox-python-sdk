"""Resource classes and instances bound to one cloud client."""

from __future__ import annotations

from asyncio import CancelledError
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
from ._metrics import AsyncSandboxMetricsMethods, SandboxMetricsMethods, _routing
from ._models import SandboxConnectionResult
from ._recipe import TemplateBuilder
from ._transport import Transport, _endpoint_url, _same_origin
from .data_plane import DataPlanePlugin, _Binding, _Session, _host, _offline_domain, _regional_domain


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
    _plugin: DataPlanePlugin | None = None
    _asynchronous = False

    def _bind(self, result, options, domain, *, offline=False, version=UNSET):
        self._transition_lock = Lock()
        session = None
        if self._plugin is not None:
            if version is UNSET:
                reported = result.sandbox.envd_version
                version = reported if self._plugin.access == "instance" and isinstance(reported, str) else None
            session = _Session(self._plugin, self._asynchronous, result, domain, options, version)
        self._binding = _Binding(result, options, domain, session, offline=offline)

    @property
    def result(self) -> SandboxConnectionResult:
        return self._binding.result

    @property
    def sandbox_id(self) -> str:
        return self._binding.sandbox.sandbox_id

    @property
    def team_id(self) -> str:
        return self._binding.sandbox.team_id

    @property
    def sandbox_domain(self) -> str:
        return self._binding.sandbox.domain

    @property
    def traffic_access_token(self) -> str | None:
        token = self._binding.sandbox.traffic_access_token
        return token if isinstance(token, str) else None

    def get_host(self, port: int) -> str:
        return _host(self.sandbox_id, self._binding.domain, port)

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
                self._binding = replace(current, closed=True)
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
        self, *, connection: SandboxConnectionResult,
        request_timeout: Optional[float] = None, api_headers: Optional[dict[str, str]] = None,
        proxy: Optional[str] = None, logger: Optional[Logger] = None,
    ) -> None:
        if not isinstance(connection, SandboxConnectionResult):
            raise TypeError("connection must be a POP SandboxConnectionResult")
        settings = self._client._connection_defaults.override(locals())
        origin = self._plugin.trusted_origin if self._plugin else None
        domain = _offline_domain(connection.sandbox, origin or settings.sandbox_url)
        self._bind(connection, settings, domain, offline=True)

    def with_options(
        self, *, api_url: Optional[str] = None, sandbox_url: Optional[str] = None,
        credential: Optional[CredentialClient] = None, request_timeout: Optional[float] = None,
        api_headers: Optional[dict[str, str]] = None, proxy: Optional[str] = None,
        retries: Optional[int] = None, logger: Optional[Logger] = None, debug: Optional[bool] = None,
    ) -> Self:
        """Apply client settings to this handle without another control request."""
        previous = self._binding
        if previous.closed:
            raise RuntimeError("Sandbox data connection is closed")
        view = self._client._view(locals(), previous.options)
        if not _same_origin(view._transport._endpoint, self._client._transport._endpoint):
            raise ValueError("use the destination client and sandbox ID to change the instance origin")
        handle_type = _bound_sandbox(view, self._plugin, self._asynchronous)
        result = handle_type.__new__(handle_type)
        settings = view._connection_defaults
        session = previous.session
        inherit = session is not None and settings.sandbox_url == previous.options.sandbox_url
        domain = previous.domain
        if previous.offline:
            origin = self._plugin.trusted_origin if self._plugin else None
            domain = _offline_domain(previous.sandbox, origin or settings.sandbox_url)
        result._bind(previous.result, settings, domain, offline=previous.offline,
                     version=session.connection.service_version if inherit else UNSET)
        if inherit:
            result._binding.session.error = session.error
        return result

    @classmethod
    def _from_control_result(cls, result, *, team_id, sandbox_id=None):
        if result.sandbox.team_id != team_id:
            raise CloudResponseContractError("$.sandbox.teamId", result.api_metadata)
        if sandbox_id is not None and result.sandbox.sandbox_id != sandbox_id:
            raise CloudResponseContractError("$.sandbox.sandboxId", result.api_metadata)
        instance = cls.__new__(cls)
        domain = _regional_domain(cls._client._transport._endpoint, result.sandbox)
        instance._bind(result, active(cls._client._connection_defaults), domain)
        return instance


class _SyncHandle(_SandboxHandle):
    def _prepare_data(self, request_timeout: float | None) -> None:
        session = self._binding.session
        if session and self._plugin.prepare:
            try:
                context = replace(session.connection, request_timeout=request_timeout)
                session.prepared(context, self._plugin.prepare(context))
            except Exception as error:
                # The remote operation succeeded. Preserve the receipt and cleanup path.
                session.error = error

    def close(self) -> None:
        """Release local resources only. The remote sandbox is unaffected."""
        self._release(self._transition())

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc) -> None:
        self.close()


class _AsyncHandle(_SandboxHandle):
    _asynchronous = True

    async def _prepare_data(self, request_timeout: float | None) -> None:
        session = self._binding.session
        if session and self._plugin.prepare_async:
            try:
                context = replace(session.connection, request_timeout=request_timeout)
                session.prepared(context, await self._plugin.prepare_async(context))
            except CancelledError as error:
                # Keep cancellation semantics and the identity of a completed cloud write.
                error.sandbox_id = self.sandbox_id
                error.request_id = self.result.request_id
                raise
            except Exception as error:
                session.error = error

    async def aclose(self) -> None:
        """Release local resources only. The remote sandbox is unaffected."""
        await self._release_async(self._transition())

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *exc) -> None:
        await self.aclose()


class ControlSandbox(_SyncHandle, SandboxMetricsMethods, resources.Sandbox):
    """Synchronous control operations without a data plugin."""


class AsyncControlSandbox(_AsyncHandle, AsyncSandboxMetricsMethods, resources.AsyncSandbox):
    """Asynchronous control operations without a data plugin."""


Sandbox = ControlSandbox
AsyncSandbox = AsyncControlSandbox


for handle, controls in ((Sandbox, resources.Sandbox), (AsyncSandbox, resources.AsyncSandbox)):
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
    if plane is None or plane is UNSET:
        plane = None
        base = AsyncControlSandbox if asynchronous else ControlSandbox
    elif isinstance(plane, DataPlanePlugin):
        base = plane.asynchronous if asynchronous else plane.sync
    else:
        raise TypeError("data_plane must be one DataPlanePlugin or None")
    return type("AsyncSandbox" if asynchronous else "Sandbox", (base,), {
        "_client": client, "__module__": __name__, "_plugin": plane,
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
        data_plane: DataPlanePlugin | None = None,
    ) -> None:
        self._data_plane = None if data_plane is UNSET else data_plane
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
        return self._view(locals(), self._connection_defaults, root=True)

    def _view(self, arguments, defaults, *, root=False):
        transport = self._transport
        endpoint = transport._endpoint if arguments["api_url"] is None else _endpoint_url(arguments["api_url"])
        credential = arguments["credential"]
        if credential is None:
            if not _same_origin(endpoint, transport._endpoint):
                raise ValueError("supply credential for the new POP origin")
            credential = transport._credential
        same = credential is transport._credential and _same_origin(endpoint, transport._endpoint)
        if not same:
            if root and self._data_plane is not None and self._data_plane.trusted_origin:
                raise ValueError("create a new AgentSandbox to select a plugin endpoint for the new origin or identity")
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
