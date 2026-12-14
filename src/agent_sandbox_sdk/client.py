"""Resource classes and instances bound to one cloud client."""

from __future__ import annotations

from dataclasses import replace
from logging import Logger
from functools import wraps
from inspect import iscoroutinefunction, signature
from typing import Optional

from alibabacloud_credentials.client import Client as CredentialClient
from typing_extensions import Self

from . import _resources as resources
from .api_client import ApiClient
from ._connection_options import ConnectionOptions, bound_control, active, reconnect
from ._control import CloudResponseContractError
from ._data import AsyncSandboxData, SandboxData, _RouteConflict, regional_envd_origin
from ._metrics import _routing
from ._models import SandboxConnectionResult
from ._recipe import TemplateBuilder
from ._transport import Transport, _endpoint_url, _same_origin


class _InstanceOperation:
    """Use the same control operation with either an explicit or a bound identity."""

    def __init__(self, method: classmethod):
        self.method = method

    def __get__(self, instance, owner):
        call = self.method.__get__(None, owner)
        if instance is None:
            return call
        # A bound operation never accepts an override for the handle's identity.
        method_signature = signature(call)
        bound_signature = method_signature.replace(parameters=[
            p for p in method_signature.parameters.values()
            if p.name not in ("sandbox_id", "team_id")
        ])
        refresh = call.__name__ == "connect"

        def completed(result):
            if refresh:
                instance._binding = result._binding
                return instance
            return result

        if iscoroutinefunction(call):
            @wraps(call)
            async def invoke(*args, **kwargs):
                bound_signature.bind(*args, **kwargs)
                with (reconnect if refresh else bound_control)(owner._client, instance._binding.options):
                    result = await call(instance.sandbox_id, *args, team_id=instance.team_id, **kwargs)
                return completed(result)
        else:
            @wraps(call)
            def invoke(*args, **kwargs):
                bound_signature.bind(*args, **kwargs)
                with (reconnect if refresh else bound_control)(owner._client, instance._binding.options):
                    result = call(instance.sandbox_id, *args, team_id=instance.team_id, **kwargs)
                return completed(result)

        invoke.__signature__ = bound_signature
        return invoke


class _SandboxHandle:
    def __init__(
        self, *, connection: SandboxConnectionResult, envd_version: str,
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
        view = self._client._view(locals(), previous.options)
        if not _same_origin(view._transport._endpoint, self._client._transport._endpoint):
            raise ValueError("use the destination client and sandbox ID to change the instance origin")
        handle_type = view.AsyncSandbox if isinstance(self, AsyncSandboxData) else view.Sandbox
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


class Sandbox(_SandboxHandle, SandboxData, resources.Sandbox):
    """A synchronous managed sandbox, optionally bound to an envd connection."""


class AsyncSandbox(_SandboxHandle, AsyncSandboxData, resources.AsyncSandbox):
    """An asynchronous managed sandbox, optionally bound to an envd connection."""


for handle, controls in ((Sandbox, resources.Sandbox), (AsyncSandbox, resources.AsyncSandbox)):
    for operation in ("get_info", "update", "kill", "pause", "connect", "allocate_l4_endpoint"):
        setattr(handle, operation, _InstanceOperation(vars(controls)[operation]))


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
    ) -> None:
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
            endpoint=str(endpoint), credential=credential, api_client=transport.api_client if same else None,
            sandbox_url=settings.sandbox_url, request_timeout=settings.request_timeout,
            api_headers=settings.api_headers, proxy=settings.proxy, logger=settings.logger,
            retries=settings.retries if settings.retries_explicit else None, debug=settings.debug,
        )

    def _options(self, request_timeout, api_headers):
        settings = active(self._connection_defaults)
        timeout = settings.request_timeout if request_timeout is None else request_timeout
        options = settings.override({"api_headers": api_headers})
        return timeout, dict(options.api_headers)
