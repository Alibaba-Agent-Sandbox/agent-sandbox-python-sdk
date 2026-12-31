"""Resource classes and instances bound to one cloud client."""

from __future__ import annotations

from dataclasses import replace
from logging import Logger
from functools import wraps
from inspect import iscoroutinefunction, signature
from typing import Optional
from typing_extensions import Self

from alibabacloud_credentials.client import Client as CredentialClient

from . import _resources as resources
from .api_client import ApiClient
from ._client_options import gateway_endpoint, pop_endpoint, scoped_client
from ._common import UNSET
from ._connection_options import ConnectionOptions, bound_control, active, reconnect
from ._control import CloudResponseContractError
from ._data import AsyncSandboxData, SandboxData
from ._models import SandboxConnectionResult
from ._preview_control import CurrentSandboxApi
from ._recipe import TemplateBuilder
from ._template_sizes import looks_managed
from ._transport import Transport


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
                prev = instance._binding.sandbox
                cur = result._binding.sandbox
                if (isinstance(prev.template_name, str) and prev.template_name
                        and isinstance(cur.template_id, str) and looks_managed(cur.template_id)
                        and cur.template_id.removesuffix("_d")[4:].rsplit("_", 2)[0] == prev.template_name):
                    updated = replace(cur, template_id=prev.template_id, template_name=prev.template_name)
                    result._binding = replace(result._binding, sandbox=updated,
                                              result=replace(result._binding.result, sandbox=updated))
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
        self, *, api_url: Optional[str] = None, sandbox_endpoint: Optional[str] = None,
        sandbox_url: Optional[str] = None,
        domain: Optional[str] = None, credential: Optional[CredentialClient] = None,
        api_key: Optional[str] = None, api_key_team_id: Optional[str] = None,
        request_timeout: Optional[float] = None, api_headers: Optional[dict[str, str]] = None,
        proxy: Optional[str] = None, retries: Optional[int] = None,
        logger: Optional[Logger] = None, debug: Optional[bool] = None,
    ) -> Self:
        """Apply call settings to this instance without another connect or a cloud lookup."""
        from ._client_options import _origin

        previous = self._binding
        view = scoped_client(self._client, locals(), previous.options)
        gateway = view._current_sandboxes.endpoint
        team = view._current_sandboxes._team_id
        if (_origin(view._transport._endpoint) != _origin(self._client._transport._endpoint)
                or _origin(gateway) != _origin(self._client._current_sandboxes.endpoint)
                or team is not None and team != self.team_id):
            raise ValueError("use the destination client and sandbox ID to change the instance origin or Team")
        handle_type = view.AsyncSandbox if isinstance(self, AsyncSandboxData) else view.Sandbox
        result = handle_type.__new__(handle_type)
        version = previous.sandbox.extra_fields.get("envdVersion") or previous.options.envd_version
        if version is None and previous.native is not None:
            version = str(previous.native._envd_version)
        origin, direct = previous.api_url, previous.direct_url
        port_domain = previous.port_domain
        if sandbox_url == "":
            origin, port_domain = view._current_sandboxes.automatic_route(previous.sandbox)
            direct = origin
        result._bind_data(previous.result, control_team_id=previous.control_team_id, envd_version=version,
                          envd_url=origin, envd_direct_url=direct,
                          port_domain=port_domain,
                          options=replace(view._connection_defaults, envd_url=previous.options.envd_url if sandbox_url is None else None,
                                          envd_direct_url=previous.options.envd_direct_url if sandbox_url is None else None,
                                          envd_version=previous.options.envd_version,
                                          require_envd_auth=previous.options.require_envd_auth))
        return result

    @classmethod
    def _from_control_result(cls, result, *, team_id, sandbox_id=None, connection_data=None):
        if result.sandbox.team_id is not UNSET and result.sandbox.team_id != team_id:
            raise CloudResponseContractError("$.sandbox.teamId", result.api_metadata)
        if sandbox_id is not None and result.sandbox.sandbox_id != sandbox_id:
            raise CloudResponseContractError("$.sandbox.sandboxId", result.api_metadata)
        instance = cls.__new__(cls)
        instance._bind_data(result, control_team_id=team_id, **(connection_data or {}))
        return instance


class Sandbox(_SandboxHandle, SandboxData, resources.Sandbox):
    """A synchronous managed sandbox, optionally bound to an envd connection."""


class AsyncSandbox(_SandboxHandle, AsyncSandboxData, resources.AsyncSandbox):
    """An asynchronous managed sandbox, optionally bound to an envd connection."""


for handle, controls in ((Sandbox, resources.Sandbox), (AsyncSandbox, resources.AsyncSandbox)):
    for operation in ("get_info", "update", "kill", "pause", "connect", "allocate_l4_endpoint", "append_mounts"):
        setattr(handle, operation, _InstanceOperation(vars(controls)[operation]))


class _Template(TemplateBuilder, resources.Template):
    """Template control and local build recipes."""


class _AsyncTemplate(TemplateBuilder, resources.AsyncTemplate):
    """Asynchronous Template control and local build recipes."""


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
        debug: bool = False, domain: Optional[str] = None,
        api_key: Optional[str] = None, api_key_team_id: Optional[str] = None,
        sandbox_endpoint: Optional[str] = None, sandbox_url: Optional[str] = None,
    ) -> None:
        endpoint = pop_endpoint(endpoint, api_url)
        if sandbox_url is None and api_client is not None:
            sandbox_url = api_client._sandbox_url
        self._connection_defaults = ConnectionOptions().override(locals())
        self._transport = Transport(endpoint, credential)
        self._transport.connection_options = self._connection_defaults
        self._transport.api_client = api_client
        self._request_timeout = request_timeout
        self._api_headers = dict(api_headers or {})
        gateway = gateway_endpoint(self._transport._endpoint, sandbox_endpoint, domain)
        self._use_team_key_resources = api_key is not None and credential is None
        self._current_sandboxes = CurrentSandboxApi(self, endpoint, str(gateway) if gateway is not None else None, api_key,
                                                  api_key_team_id)
        if api_client is not None and not any(api_client._matches(url) for url in (self._transport._endpoint, self._current_sandboxes.endpoint) if url is not None):
            raise ValueError("api_client must use one of this SDK client's control origins")
        resource_classes = {**resources.RESOURCE_CLASSES, "Sandbox": Sandbox, "AsyncSandbox": AsyncSandbox,
                            "Template": _Template, "AsyncTemplate": _AsyncTemplate}
        for name, base in resource_classes.items():
            bound = type(name, (base,), {"_client": self, "__module__": __name__})
            setattr(self, name, bound)

    def with_options(
        self, *, api_url: Optional[str] = None, sandbox_endpoint: Optional[str] = None,
        sandbox_url: Optional[str] = None,
        domain: Optional[str] = None, credential: Optional[CredentialClient] = None,
        api_key: Optional[str] = None, api_key_team_id: Optional[str] = None,
        request_timeout: Optional[float] = None, api_headers: Optional[dict[str, str]] = None,
        proxy: Optional[str] = None, retries: Optional[int] = None,
        logger: Optional[Logger] = None, debug: Optional[bool] = None,
    ) -> AgentSandbox:
        """Use these settings on this view only. Omitted options inherit the client defaults."""
        return scoped_client(self, locals())

    def _options(self, request_timeout, api_headers):
        settings = active(self._connection_defaults)
        timeout = settings.request_timeout if request_timeout is None else request_timeout
        options = settings.override({"api_headers": api_headers})
        return timeout, dict(options.api_headers)
