"""Bind E2B's data clients locally to a single verified Sandbox connection."""

import re
from dataclasses import dataclass
from ipaddress import ip_address
from typing import Generic, Optional, TypeVar
from urllib.parse import urlsplit

from e2b import AsyncSandbox as NativeAsyncSandbox
from e2b import Sandbox as NativeSandbox
from e2b.connection_config import ConnectionConfig
from e2b.sandbox_async.commands.command import Commands as AsyncCommands
from e2b.sandbox_async.commands.pty import Pty as AsyncPty
from e2b.sandbox_async.filesystem.filesystem import Filesystem as AsyncFilesystem
from e2b.sandbox_sync.commands.command import Commands
from e2b.sandbox_sync.commands.pty import Pty
from e2b.sandbox_sync.filesystem.filesystem import Filesystem
from packaging.version import InvalidVersion, Version

from ._models import SandboxConnectionInfo, SandboxConnectionResult


_REGIONAL_DOMAIN = re.compile(r"([a-z0-9-]+)\.(?:e2b\.fc|sandbox)\.aliyuncs\.com")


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
    if not _header_text(sandbox_id):
        return False
    expected = f"{ConnectionConfig.envd_port}-{sandbox_id.lower()}"
    domain = domain.lower().rstrip(".")
    issued_domain = _REGIONAL_DOMAIN.fullmatch(domain)
    region = issued_domain[1] if issued_domain else None
    matched = False
    for name, url in (("envd_url", origin), ("envd_direct_url", direct)):
        if url is None:
            continue
        label, _, suffix = urlsplit(url).hostname.rstrip(".").partition(".")
        regional = _REGIONAL_DOMAIN.fullmatch(suffix)
        if regional:
            if region and region != regional[1]:
                raise ValueError(f"{name} identifies a different region")
            region = regional[1]
        if not suffix or (suffix != domain and not regional):
            continue
        if label == expected:
            matched = matched or suffix == domain
        elif re.fullmatch(r"[0-9]+-[^.]+", label):
            raise ValueError(f"{name} identifies a different instance or service port")
        elif name == "envd_direct_url" and label == "sandbox":
            # Signed files are consumed by external clients without the
            # sandbox routing headers. A shared E2B gateway cannot route them.
            raise ValueError("envd_direct_url requires an instance-specific file origin")
    return matched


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
    result: SandboxConnectionResult
    sandbox: SandboxConnectionInfo
    control_team_id: Optional[str]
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
        connection: SandboxConnectionResult,
        *,
        control_team_id: Optional[str] = None,
        envd_version: Optional[str] = None,
        envd_url: Optional[str] = None,
        envd_direct_url: Optional[str] = None,
    ) -> None:
        """Swap complete snapshots on reconnect; existing native subobjects keep theirs."""
        if not isinstance(connection, SandboxConnectionResult):
            raise TypeError("connection must be a POP SandboxConnectionResult")
        sandbox = connection.sandbox
        token = sandbox.access_token
        issued_version = sandbox.extra_fields.get("envdVersion")
        if issued_version is not None and envd_version is not None and issued_version != envd_version:
            raise ValueError("envd_version disagrees with the current Sandbox response")
        origin = _origin(envd_url, "envd_url")
        direct = _origin(envd_direct_url, "envd_direct_url")
        try:
            version = Version(envd_version) if envd_version is not None else None
        except InvalidVersion:
            raise ValueError("envd_version must be a valid version") from None

        sandbox_id = sandbox.sandbox_id
        domain = sandbox.domain if _header_text(sandbox.domain) else ""
        port_route_confirmed = _check_routing(origin, direct, sandbox_id, domain)
        missing = tuple(
            key for key, available in (
                ("sandbox_id", _header_text(sandbox_id)),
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
            # E2B otherwise reads its default domain from the process environment.
            config = _DataConfig(origin=origin, direct=direct, domain=domain or urlsplit(origin).hostname,
                                 headers=headers)
            native = self._native_type(
                sandbox_id=sandbox_id,
                sandbox_domain=domain,
                envd_version=version,
                envd_access_token=token,
                traffic_access_token=None,
                connection_config=config,
            )

        self._binding = _Binding(
            connection, sandbox, control_team_id, native, origin, direct, port_route_confirmed, missing
        )

    @property
    def result(self) -> SandboxConnectionResult:
        return self._binding.result

    @property
    def sandbox_id(self) -> str:
        return self._binding.sandbox.sandbox_id

    @property
    def team_id(self) -> str:
        scope = self._binding.control_team_id or self._binding.sandbox.team_id
        if not isinstance(scope, str) or not scope:
            raise DataConnectionUnavailable(self.sandbox_id, ("team_id",))
        return scope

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
