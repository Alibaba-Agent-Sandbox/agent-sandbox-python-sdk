"""Bind E2B's data clients locally to a single verified Sandbox connection."""

import re
from dataclasses import dataclass, field
from ipaddress import ip_address
from typing import Generic, Mapping, Optional, TypeVar, Union
from urllib.parse import urlsplit

from e2b import AsyncSandbox as NativeAsyncSandbox
from e2b import Sandbox as NativeSandbox
from e2b.api.client.models.sandbox import Sandbox as CurrentCreateResponse
from e2b.api.client.models.sandbox_detail import SandboxDetail as CurrentDetailResponse
from e2b.connection_config import ConnectionConfig
from e2b.sandbox_async.commands.command import Commands as AsyncCommands
from e2b.sandbox_async.commands.pty import Pty as AsyncPty
from e2b.sandbox_async.filesystem.filesystem import Filesystem as AsyncFilesystem
from e2b.sandbox_sync.commands.command import Commands
from e2b.sandbox_sync.commands.pty import Pty
from e2b.sandbox_sync.filesystem.filesystem import Filesystem
from packaging.version import InvalidVersion, Version

from . import _version
from ._common import UNSET, UnsetType
from ._models import SandboxConnectionInfo, SandboxConnectionResult


_INVALID_IDENTITY = object()


class DataConnectionUnavailable(Exception):
    """A control handle exists but lacks connection information for this operation."""

    def __init__(self, sandbox_id: str, missing_fields: tuple[str, ...]):
        self.sandbox_id = sandbox_id
        self.missing_fields = missing_fields
        super().__init__(f"Sandbox {sandbox_id}: missing {', '.join(missing_fields)}")


def _loopback(host: str) -> bool:
    if host == "localhost":
        return True
    try:
        return ip_address(host).is_loopback
    except ValueError:
        return False


def _origin(value: Optional[str], name: str) -> Optional[str]:
    """Accept an explicitly supplied envd origin. Keep tokens out of validation errors."""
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


def _check_routing(origin: Optional[str], direct: Optional[str], sandbox_id: str, domain: str) -> bool:
    """Recognize E2B port routes while permitting an explicitly trusted custom gateway."""
    if not _header_text(sandbox_id) or not _header_text(domain):
        return False
    suffix = "." + domain.lower().rstrip(".")
    expected = f"{ConnectionConfig.envd_port}-{sandbox_id.lower()}{suffix}"
    matched = False
    for name, url in (("envd_url", origin), ("envd_direct_url", direct)):
        if url is None:
            continue
        host = urlsplit(url).hostname.rstrip(".")
        if host == expected:
            matched = True
        elif host.endswith(suffix) and re.fullmatch(r"[0-9]+-[^.]+", host.removesuffix(suffix)):
            raise ValueError(f"{name} identifies a different instance or service port")
        elif name == "envd_direct_url" and host == "sandbox" + suffix:
            # Signed files are consumed by external clients without the
            # sandbox routing headers. A shared E2B gateway cannot route them.
            raise ValueError("envd_direct_url requires an instance-specific file origin")
    return matched


@dataclass(frozen=True, kw_only=True, repr=False)
class CurrentSandboxConnection:
    """Instance connection and identity fields returned by the current Express control API."""

    sandbox_id: str
    domain: str
    envd_version: str
    envd_access_token: str
    traffic_access_token: Optional[str] = None
    _identity: dict[str, object] = field(default_factory=dict, init=False, compare=False)

    def _identity_text(self, wire: str) -> Union[str, None, UnsetType]:
        value = self._identity.get(wire, UNSET)
        if isinstance(value, (str, UnsetType)) or value is None:
            return value
        raise ValueError(f"invalid current Sandbox response field: {wire}")

    @property
    def template_id(self) -> Union[str, None, UnsetType]:
        return self._identity_text("templateID")

    @property
    def client_id(self) -> Union[str, None, UnsetType]:
        return self._identity_text("clientID")

    @property
    def alias(self) -> Union[str, None, UnsetType]:
        return self._identity_text("alias")

    @classmethod
    def from_response(
        cls, response: Union[Mapping[str, object], CurrentCreateResponse, CurrentDetailResponse]
    ) -> "CurrentSandboxConnection":
        """Read the current create/connect response JSON or its official E2B model."""
        if isinstance(response, (CurrentCreateResponse, CurrentDetailResponse)):
            response = response.to_dict()
        if not isinstance(response, Mapping):
            raise TypeError("expected current Sandbox response JSON or an E2B Sandbox response model")
        values: dict[str, str] = {}
        for name in ("sandboxID", "domain", "envdVersion", "envdAccessToken"):
            value = response.get(name)
            if not isinstance(value, str) or not _header_text(value):
                raise ValueError(f"missing or invalid current Sandbox response field: {name}")
            values[name] = value
        traffic = response.get("trafficAccessToken")
        if traffic is not None and not isinstance(traffic, str):
            raise ValueError("invalid current Sandbox response field: trafficAccessToken")
        connection = cls(sandbox_id=values["sandboxID"], domain=values["domain"],
                         envd_version=values["envdVersion"], envd_access_token=values["envdAccessToken"],
                         traffic_access_token=traffic)
        # A malformed descriptive field must still leave the created instance usable for cleanup.
        for wire in ("templateID", "clientID", "alias"):
            if wire in response:
                value = response[wire]
                connection._identity[wire] = value if isinstance(value, str) or value is None else _INVALID_IDENTITY
        return connection


class _DataConfig(ConnectionConfig):
    """Keep the E2B file-signing origin separate from its HTTP/RPC address."""

    def __init__(self, *, origin: str, direct: Optional[str], domain: str, headers: dict[str, str]):
        super().__init__(
            domain=domain,
            debug=False,
            api_url=origin,
            sandbox_url=origin,
            extra_sandbox_headers=headers,
        )
        # E2B's constructor reads E2B_API_KEY when omitted. This private config
        # never makes control calls or retains that unrelated credential.
        self.api_key = None
        self._file_origin = direct

    def get_sandbox_direct_url(self, sandbox_id: str, sandbox_domain: str) -> str:
        # The public URL helpers gate missing origins before calling E2B.
        return self._file_origin or ""


_Native = TypeVar("_Native", NativeSandbox, NativeAsyncSandbox)


@dataclass(frozen=True, repr=False)
class _Binding(Generic[_Native]):
    result: Union[SandboxConnectionResult, CurrentSandboxConnection]
    sandbox: Union[SandboxConnectionInfo, CurrentSandboxConnection]
    native: Optional[_Native]
    api_url: Optional[str]
    direct_url: Optional[str]
    port_route_confirmed: bool
    missing: tuple[str, ...]


class _DataMethods(Generic[_Native]):
    _native_type: type[_Native]
    _binding: _Binding[_Native]

    def _bind_data(
        self,
        connection: Union[SandboxConnectionResult, CurrentSandboxConnection],
        *,
        envd_version: Optional[str] = None,
        envd_url: Optional[str] = None,
        envd_direct_url: Optional[str] = None,
    ) -> None:
        """Swap complete snapshots on reconnect; existing native subobjects keep theirs."""
        if isinstance(connection, CurrentSandboxConnection):
            if _version.TARGET_API:
                raise TypeError("this version requires a target SandboxConnectionResult")
            if envd_version is not None and envd_version != connection.envd_version:
                raise ValueError("envd_version disagrees with the current Sandbox response")
            sandbox = connection
            token = connection.envd_access_token
            envd_version = connection.envd_version
        elif isinstance(connection, SandboxConnectionResult):
            sandbox = connection.sandbox
            token = sandbox.access_token
        else:
            raise TypeError("invalid Sandbox connection result")
        origin = _origin(envd_url, "envd_url")
        direct = _origin(envd_direct_url, "envd_direct_url")
        try:
            version = Version(envd_version) if envd_version is not None else None
        except InvalidVersion:
            raise ValueError("envd_version must be a valid version") from None

        sandbox_id = sandbox.sandbox_id
        domain = sandbox.domain
        port_route_confirmed = _check_routing(origin, direct, sandbox_id, domain)
        missing = tuple(
            key for key, available in (
                ("sandbox_id", _header_text(sandbox_id)),
                ("domain", _header_text(domain)),
                ("access_token", _header_text(token)),
                ("envd_version", version is not None),
                ("envd_url", origin is not None),
            ) if not available
        )
        native = None
        if not missing:
            headers = {
                "E2b-Sandbox-Id": sandbox_id,
                "E2b-Sandbox-Port": str(ConnectionConfig.envd_port),
                "X-Access-Token": token,
            }
            config = _DataConfig(origin=origin, direct=direct, domain=domain, headers=headers)
            native = self._native_type(
                sandbox_id=sandbox_id,
                sandbox_domain=domain,
                envd_version=version,
                envd_access_token=token,
                traffic_access_token=None,
                connection_config=config,
            )

        self._binding = _Binding(
            connection, sandbox, native, origin, direct, port_route_confirmed, missing
        )

    @property
    def result(self) -> Union[SandboxConnectionResult, CurrentSandboxConnection]:
        return self._binding.result

    @property
    def sandbox_id(self) -> str:
        return self._binding.sandbox.sandbox_id

    @property
    def team_id(self) -> str:
        sandbox = self._binding.sandbox
        if isinstance(sandbox, CurrentSandboxConnection):
            if hasattr(self, "_control_team_id"):
                return self._control_team_id
            raise DataConnectionUnavailable(sandbox.sandbox_id, ("team_id",))
        return sandbox.team_id

    @property
    def sandbox_domain(self) -> str:
        return self._binding.sandbox.domain

    @property
    def traffic_access_token(self) -> Optional[str]:
        token = self._binding.sandbox.traffic_access_token
        return token if isinstance(token, str) else None

    @property
    def envd_api_url(self) -> str:
        binding = self._binding
        if binding.api_url is None:
            raise DataConnectionUnavailable(binding.sandbox.sandbox_id, ("envd_url",))
        return binding.api_url

    @property
    def envd_direct_url(self) -> str:
        binding = self._binding
        if binding.direct_url is None:
            raise DataConnectionUnavailable(binding.sandbox.sandbox_id, ("envd_direct_url",))
        return binding.direct_url

    @property
    def _native(self) -> _Native:
        binding = self._binding
        if binding.native is None:
            raise DataConnectionUnavailable(binding.sandbox.sandbox_id, binding.missing)
        return binding.native

    def _file_client(self) -> _Native:
        binding = self._binding
        if binding.direct_url is None or binding.native is None:
            missing = binding.missing + (("envd_direct_url",) if binding.direct_url is None else ())
            raise DataConnectionUnavailable(binding.sandbox.sandbox_id, missing)
        return binding.native

    def download_url(
        self, path: str, user: Optional[str] = None, use_signature_expiration: Optional[int] = None
    ) -> str:
        return self._file_client().download_url(path, user, use_signature_expiration)

    def upload_url(
        self, path: str, user: Optional[str] = None, use_signature_expiration: Optional[int] = None
    ) -> str:
        return self._file_client().upload_url(path, user, use_signature_expiration)

    def get_host(self, port: int) -> str:
        binding = self._binding
        if not binding.port_route_confirmed:
            raise DataConnectionUnavailable(binding.sandbox.sandbox_id, ("port_route",))
        if binding.native is not None:
            return binding.native.get_host(port)
        # Computing an established hostname still works without an envd token or version.
        sandbox = binding.sandbox
        return f"{port}-{sandbox.sandbox_id}.{sandbox.domain}"


class SandboxData(_DataMethods[NativeSandbox]):
    _native_type = NativeSandbox

    @property
    def files(self) -> Filesystem:
        return self._native.files

    @property
    def commands(self) -> Commands:
        return self._native.commands

    @property
    def pty(self) -> Pty:
        return self._native.pty

    def is_running(self, request_timeout: Optional[float] = None) -> bool:
        return self._native.is_running(request_timeout)


class AsyncSandboxData(_DataMethods[NativeAsyncSandbox]):
    _native_type = NativeAsyncSandbox

    @property
    def files(self) -> AsyncFilesystem:
        return self._native.files

    @property
    def commands(self) -> AsyncCommands:
        return self._native.commands

    @property
    def pty(self) -> AsyncPty:
        return self._native.pty

    async def is_running(self, request_timeout: Optional[float] = None) -> bool:
        return await self._native.is_running(request_timeout)
