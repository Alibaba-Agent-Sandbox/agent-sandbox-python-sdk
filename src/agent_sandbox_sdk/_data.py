"""Bind E2B's data clients locally to a single verified Sandbox connection."""

import re
from copy import copy
from dataclasses import dataclass, replace
from ipaddress import ip_address
from types import SimpleNamespace
from typing import Generic, Optional, TypeVar
from urllib.parse import urlsplit

import httpx
from e2b import AsyncSandbox as NativeAsyncSandbox
from e2b import Sandbox as NativeSandbox
from e2b.api import envd_pool_shard, proxy_to_config
from e2b.connection_config import ConnectionConfig
from e2b.envd import client_async as async_rpc
from e2b.envd import client_sync as sync_rpc
from e2b.sandbox_async.commands.command import Commands as AsyncCommands
from e2b.sandbox_async.commands.pty import Pty as AsyncPty
from e2b.sandbox_async.filesystem.filesystem import Filesystem as AsyncFilesystem
from e2b.sandbox_sync.commands.command import Commands
from e2b.sandbox_sync.commands.pty import Pty
from e2b.sandbox_sync.filesystem.filesystem import Filesystem
from packaging.version import InvalidVersion, Version
from pyqwest import Client as AsyncHTTPClient, SyncClient as SyncHTTPClient

from ._connection_options import ConnectionOptions, active, http_options
from ._metrics import AsyncSandboxMetricsMethods, SandboxMetricsMethods
from ._git import AsyncGit, Git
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


_DNS_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", re.ASCII | re.IGNORECASE)


def regional_envd_origin(endpoint: httpx.URL, sandbox: SandboxConnectionInfo) -> Optional[str]:
    """Only derive the standard instance route in the authenticated POP endpoint's region."""
    if endpoint.scheme != "https" or endpoint.port is not None or not _header_text(sandbox.domain):
        return None
    domain = sandbox.domain.lower()
    issued = _REGIONAL_DOMAIN.fullmatch(domain)
    official = issued and endpoint.host == f"sandbox.{issued[1].removesuffix('-vpc')}.aliyuncs.com"
    custom = "." in domain and endpoint.host == "api." + domain
    if not (official or custom):
        return None
    instance_label = f"{ConnectionConfig.envd_port}-{sandbox.sandbox_id}"
    if not _DNS_LABEL.fullmatch(sandbox.sandbox_id) or not _DNS_LABEL.fullmatch(instance_label):
        return None
    return f"https://{instance_label}.{sandbox.domain}"


def _health_version(response: httpx.Response) -> Optional[str]:
    versions = response.headers.get_list("X-Envd-Version")
    if not response.is_success or len(versions) != 1:
        return None
    reported = versions[0]
    # The same hosted instance reports this build in /health and 0.6.1 at creation.
    if reported == "0.6.1-microsandbox-20260602":
        return "0.6.1"
    if len(reported) > 128:
        return None
    try:
        version = Version(reported)
    except InvalidVersion:
        return None
    return reported if str(version) == reported and version.local is None else None


def _health_timeout(request_timeout: Optional[float]) -> float:
    # A best-effort read following a successful control write should always be bounded.
    return min(request_timeout, 5.0) if request_timeout else 5.0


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

    def __init__(self, *, origin: str, direct: Optional[str], domain: str, headers: dict[str, str], options: ConnectionOptions):
        super().__init__(
            domain=domain,
            debug=False,
            # Supplying an explicit value bypasses E2B's ambient Team-key lookup.
            api_key="unused-for-envd",
            api_url=origin,
            sandbox_url=origin,
            extra_sandbox_headers=headers,
            api_headers={"User-Agent": options.api_headers["user-agent"]} if "user-agent" in options.api_headers else None,
            request_timeout=options.request_timeout, logger=options.logger, proxy=options.proxy,
            retries=options.retries,
        )
        self.api_key = None
        self._file_origin = direct

    def get_sandbox_direct_url(self, sandbox_id: str, sandbox_domain: str) -> str:
        # The public URL helpers gate missing origins before calling E2B.
        return self._file_origin or ""


_Native = TypeVar("_Native", NativeSandbox, NativeAsyncSandbox)


def _configure_regional_streams(native: _Native, origin: str) -> None:
    route = urlsplit(origin)
    label, _, domain = route.hostname.rstrip(".").partition(".")
    if not (
        route.scheme == "https" and route.port in (None, 443)
        and label == f"{ConnectionConfig.envd_port}-{native.sandbox_id.lower()}"
        and _REGIONAL_DOMAIN.fullmatch(domain)
    ):
        return

    # An open output stream on the regional route can stall other requests
    # in the same pool. E2B's HTTP/1.1 pool keeps these streams separate.
    config = native.connection_config
    if isinstance(native, NativeAsyncSandbox):
        rpc, http_client = async_rpc, AsyncHTTPClient
    else:
        rpc, http_client = sync_rpc, SyncHTTPClient
    pool = rpc.get_pyqwest_transport(proxy_to_config(config.proxy), http2=False, pool_shard=envd_pool_shard(config))
    streaming = http_client(rpc.PlainHTTPErrorTransport(pool))
    for component in (native.commands, native.pty, native.files):
        client = component._rpc
        normal = client._http_client
        client._http_client = SimpleNamespace(get=normal.get, post=normal.post, stream=streaming.stream)


@dataclass(frozen=True, repr=False)
class _Binding(Generic[_Native]):
    result: SandboxConnectionResult
    sandbox: SandboxConnectionInfo
    native: Optional[_Native]
    api_url: Optional[str]
    direct_url: Optional[str]
    port_route_confirmed: bool
    missing: tuple[str, ...]
    options: ConnectionOptions


class _DataMethods(Generic[_Native]):
    _native_type: type[_Native]
    _binding: _Binding[_Native]

    def _bind_data(
        self,
        connection: SandboxConnectionResult,
        *,
        envd_version: Optional[str] = None,
        envd_url: Optional[str] = None,
        envd_direct_url: Optional[str] = None,
        options: Optional[ConnectionOptions] = None,
        require_envd_auth: Optional[bool] = None,
    ) -> None:
        """Swap complete snapshots on reconnect; existing native subobjects keep theirs."""
        if not isinstance(connection, SandboxConnectionResult):
            raise TypeError("connection must be a POP SandboxConnectionResult")
        settings = options or active(getattr(getattr(self, "_client", None), "_connection_defaults", None))
        if require_envd_auth is not None:
            settings = replace(settings, require_envd_auth=require_envd_auth)
        sandbox = connection.sandbox
        envd_url = settings.envd_url or envd_url
        envd_direct_url = settings.envd_direct_url or envd_direct_url
        envd_version = envd_version or settings.envd_version
        token = sandbox.access_token
        origin = _origin(envd_url, "envd_url")
        direct = _origin(envd_direct_url, "envd_direct_url")
        try:
            version = Version(envd_version) if envd_version is not None else None
        except InvalidVersion:
            raise ValueError("envd_version must be a valid version") from None

        sandbox_id = sandbox.sandbox_id
        domain = sandbox.domain if _header_text(sandbox.domain) else ""
        port_route_confirmed = _check_routing(origin, direct, sandbox_id, domain)
        if _header_text(sandbox_id) and _header_text(domain) and _REGIONAL_DOMAIN.fullmatch(domain.lower()):
            port_route_confirmed = True
        missing = tuple(
            key for key, available in (
                ("sandbox_id", _header_text(sandbox_id)),
                ("domain", _header_text(domain)),
                ("access_token", _header_text(token) or not settings.require_envd_auth),
                ("envd_version", version is not None),
                ("envd_url", origin is not None),
            ) if not available
        )
        native = None
        if not missing:
            headers = {
                "E2b-Sandbox-Id": sandbox_id,
                "E2b-Sandbox-Port": str(ConnectionConfig.envd_port),
            }
            if _header_text(token):
                headers["X-Access-Token"] = token
            else:
                token = None
            config = _DataConfig(origin=origin, direct=direct, domain=domain, headers=headers, options=settings)
            native = self._native_type(
                sandbox_id=sandbox_id,
                sandbox_domain=domain,
                envd_version=version,
                envd_access_token=token,
                traffic_access_token=None,
                connection_config=config,
            )
            native._git = AsyncGit(native.commands) if isinstance(native, NativeAsyncSandbox) else Git(native.commands)
            _configure_regional_streams(native, origin)

        self._binding = _Binding(
            connection, sandbox, native, origin, direct, port_route_confirmed, missing, settings
        )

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
    def connection_config(self) -> ConnectionConfig:
        """Return a local snapshot of the active instance's envd connection."""
        config = copy(self._native.connection_config)
        config.headers = config.headers.copy()
        return config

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

    def _health_request(self) -> Optional[httpx.Request]:
        binding = self._binding
        if binding.native is not None or binding.api_url is None or not _header_text(binding.sandbox.access_token):
            return None
        headers = {"X-Access-Token": binding.sandbox.access_token}
        if agent := binding.options.api_headers.get("user-agent"):
            headers["User-Agent"] = agent
        return httpx.Request("GET", f"{binding.api_url}/health", headers=headers)

    def _bind_health_version(self, response: httpx.Response) -> None:
        version = _health_version(response)
        if version is not None:
            binding = self._binding
            self._bind_data(binding.result, envd_version=version, envd_url=binding.api_url,
                            envd_direct_url=binding.direct_url, options=binding.options)

    def download_url(
        self, path: str, user: Optional[str] = None, use_signature_expiration: Optional[int] = None
    ) -> str:
        return self._file_client().download_url(path, user, use_signature_expiration)

    def upload_url(
        self, path: str, user: Optional[str] = None, use_signature_expiration: Optional[int] = None
    ) -> str:
        return self._file_client().upload_url(path, user, use_signature_expiration)

    def get_mcp_url(self) -> str:
        """Return this sandbox's MCP gateway URL on port 50005."""
        return f"https://{self.get_host(NativeSandbox.mcp_port)}/mcp"

    def get_host(self, port: int) -> str:
        binding = self._binding
        if not binding.port_route_confirmed:
            raise DataConnectionUnavailable(binding.sandbox.sandbox_id, ("port_route",))
        if binding.native is not None:
            return binding.native.get_host(port)
        # Computing an established hostname still works without an envd token or version.
        sandbox = binding.sandbox
        return f"{port}-{sandbox.sandbox_id}.{sandbox.domain}"


class SandboxData(SandboxMetricsMethods, _DataMethods[NativeSandbox]):
    _native_type = NativeSandbox

    def _discover_envd_version(self, request_timeout: Optional[float]) -> None:
        request = self._health_request()
        if request is None:
            return
        try:
            with httpx.Client(timeout=_health_timeout(request_timeout), follow_redirects=False, **http_options(self._binding.options)) as client:
                response = client.send(request, stream=True)
                try:
                    self._bind_health_version(response)
                finally:
                    response.close()
        except httpx.RequestError:
            pass  # The successful control operation still owns a usable handle.

    @property
    def files(self) -> Filesystem:
        return self._native.files

    @property
    def commands(self) -> Commands:
        return self._native.commands

    @property
    def git(self) -> Git:
        return self._native.git

    @property
    def pty(self) -> Pty:
        return self._native.pty

    def get_mcp_token(self) -> Optional[str]:
        return self._native.get_mcp_token()

    def is_running(self, request_timeout: Optional[float] = None) -> bool:
        return self._native.is_running(request_timeout)


class AsyncSandboxData(AsyncSandboxMetricsMethods, _DataMethods[NativeAsyncSandbox]):
    _native_type = NativeAsyncSandbox

    async def _discover_envd_version(self, request_timeout: Optional[float]) -> None:
        request = self._health_request()
        if request is None:
            return
        try:
            async with httpx.AsyncClient(timeout=_health_timeout(request_timeout), follow_redirects=False, **http_options(self._binding.options, asynchronous=True)) as client:
                response = await client.send(request, stream=True)
                try:
                    self._bind_health_version(response)
                finally:
                    await response.aclose()
        except httpx.RequestError:
            pass

    @property
    def files(self) -> AsyncFilesystem:
        return self._native.files

    @property
    def commands(self) -> AsyncCommands:
        return self._native.commands

    @property
    def git(self) -> AsyncGit:
        return self._native.git

    @property
    def pty(self) -> AsyncPty:
        return self._native.pty

    async def get_mcp_token(self) -> Optional[str]:
        return await self._native.get_mcp_token()

    async def is_running(self, request_timeout: Optional[float] = None) -> bool:
        return await self._native.is_running(request_timeout)
