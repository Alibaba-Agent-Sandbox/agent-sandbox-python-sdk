"""Resource classes and instances bound to one cloud client."""

from __future__ import annotations

from functools import wraps
from inspect import iscoroutinefunction, signature
from typing import Optional

from alibabacloud_credentials.client import Client as CredentialClient

from . import _resources as resources
from ._common import UNSET, UnsetType
from ._control import CloudResponseContractError
from ._data import AsyncSandboxData, SandboxData
from ._models import SandboxConnectionResult
from ._preview_control import CurrentSandboxApi
from ._profile_operations import AsyncTemplateOperation, TemplateOperation, get_operation, resolve_id
from ._profile_registry import TemplateProfileStore
from ._recipe import TemplateBuilder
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
                instance._binding = result._binding
                return instance
            return result

        if iscoroutinefunction(call):
            @wraps(call)
            async def invoke(*args, **kwargs):
                bound_signature.bind(*args, **kwargs)
                result = await call(instance.sandbox_id, *args, team_id=instance.team_id, **kwargs)
                return completed(result)
        else:
            @wraps(call)
            def invoke(*args, **kwargs):
                bound_signature.bind(*args, **kwargs)
                result = call(instance.sandbox_id, *args, team_id=instance.team_id, **kwargs)
                return completed(result)

        invoke.__signature__ = bound_signature
        return invoke


class _SandboxHandle:
    def __init__(
        self, *, connection: SandboxConnectionResult, envd_version: str,
        envd_url: str, envd_direct_url: Optional[str] = None,
    ) -> None:
        self._bind_data(connection, envd_version=envd_version,
                        envd_url=envd_url, envd_direct_url=envd_direct_url)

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
    for operation in ("get_info", "update", "kill", "pause", "connect", "allocate_l4_endpoint"):
        setattr(handle, operation, _InstanceOperation(vars(controls)[operation]))


class _Template(TemplateBuilder, resources.Template):
    @classmethod
    def get_operation(cls, operation_id: Optional[str] = None, *, team_id: str, client_token: Optional[str] = None,
                      request_timeout: Optional[float] = None, api_headers: Optional[dict[str, str]] = None) -> TemplateOperation:
        return get_operation(cls, operation_id, team_id, client_token, request_timeout, api_headers, asynchronous=False)

    @classmethod
    def resolve_id(cls, template_id: str, *, team_id: str, cpu: float | UnsetType = UNSET,
                   memory_size: int | UnsetType = UNSET, request_timeout: Optional[float] = None,
                   api_headers: Optional[dict[str, str]] = None) -> str:
        """Return the physical template ID for a size without creating an instance."""
        return resolve_id(cls, template_id, team_id, cpu, memory_size, request_timeout, api_headers, asynchronous=False)


class _AsyncTemplate(TemplateBuilder, resources.AsyncTemplate):
    @classmethod
    async def get_operation(cls, operation_id: Optional[str] = None, *, team_id: str, client_token: Optional[str] = None,
                            request_timeout: Optional[float] = None, api_headers: Optional[dict[str, str]] = None) -> AsyncTemplateOperation:
        return await get_operation(cls, operation_id, team_id, client_token, request_timeout, api_headers, asynchronous=True)

    @classmethod
    async def resolve_id(cls, template_id: str, *, team_id: str, cpu: float | UnsetType = UNSET,
                         memory_size: int | UnsetType = UNSET, request_timeout: Optional[float] = None,
                         api_headers: Optional[dict[str, str]] = None) -> str:
        return await resolve_id(cls, template_id, team_id, cpu, memory_size, request_timeout, api_headers, asynchronous=True)


class AgentSandbox:
    """Bind the SDK's resource classes to a POP endpoint and credential provider."""

    Sandbox: type[Sandbox]
    AsyncSandbox: type[AsyncSandbox]
    Template: type[_Template]
    AsyncTemplate: type[_AsyncTemplate]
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
    WarmPool: type[resources.WarmPool]
    AsyncWarmPool: type[resources.AsyncWarmPool]
    TemplateCache: type[resources.TemplateCache]
    AsyncTemplateCache: type[resources.AsyncTemplateCache]

    def __init__(
        self, *, endpoint: str, credential: Optional[CredentialClient] = None,
        request_timeout: Optional[float] = None,
        api_headers: Optional[dict[str, str]] = None,
        api_key: Optional[str] = None, api_key_team_id: Optional[str] = None,
        sandbox_endpoint: Optional[str] = None, create_api_key_if_missing: bool = False,
        template_profile_store: Optional[TemplateProfileStore] = None,
    ) -> None:
        self._profile_store = template_profile_store
        self._transport = Transport(endpoint, credential)
        self._request_timeout = request_timeout
        self._api_headers = dict(api_headers or {})
        self._current_sandboxes = CurrentSandboxApi(self, endpoint, sandbox_endpoint, api_key,
                                                  api_key_team_id, create_api_key_if_missing)
        resource_classes = {**resources.RESOURCE_CLASSES, "Sandbox": Sandbox, "AsyncSandbox": AsyncSandbox,
                            "Template": _Template, "AsyncTemplate": _AsyncTemplate}
        for name, base in resource_classes.items():
            bound = type(name, (base,), {"_client": self, "__module__": __name__})
            setattr(self, name, bound)

    def _options(self, request_timeout, api_headers):
        timeout = self._request_timeout if request_timeout is None else request_timeout
        headers = self._api_headers if api_headers is None else api_headers
        return timeout, dict(headers)
