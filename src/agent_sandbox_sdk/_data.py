"""Bind E2B's data clients locally to a single verified Sandbox connection."""

import re
from copy import copy
from dataclasses import dataclass
from functools import wraps
from ipaddress import ip_address
from types import SimpleNamespace
from typing import Generic, Optional, TypeVar
from urllib.parse import urlsplit

import httpx
from e2b import AsyncSandbox as NativeAsyncSandbox
from e2b import Sandbox as NativeSandbox
from e2b.api import envd_pool_shard, proxy_to_config
from e2b.api import client_async, client_sync
from e2b.connection_config import READ_TIMEOUT
from e2b.envd import client_async as async_rpc
from e2b.envd import client_sync as sync_rpc
from e2b.envd.versions import ENVD_OCTET_STREAM_UPLOAD
from e2b.sandbox.main import SandboxBase
from e2b.sandbox_async.commands.command import Commands as AsyncCommands
from e2b.sandbox_async.commands.pty import Pty as AsyncPty
from e2b.sandbox_async.filesystem.filesystem import Filesystem as AsyncFilesystem
from e2b.sandbox_sync.commands.command import Commands
from e2b.sandbox_sync.commands.pty import Pty
from e2b.sandbox_sync.filesystem.filesystem import Filesystem
from packaging.version import InvalidVersion, Version
from pyqwest import Client as AsyncHTTPClient, SyncClient as SyncHTTPClient

from .api_client import ConnectionConfig
from ._connection_options import ConnectionOptions, active, envd_release, http_options, log_http, log_response
from ._metrics import AsyncSandboxMetricsMethods, SandboxMetricsMethods
from ._git import AsyncGit, Git
from ._proxy import DIRECT_CONNECTION
from ._models import SandboxConnectionInfo, SandboxConnectionResult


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
    instance_label = f"{ConnectionConfig.envd_port}-{sandbox.sandbox_id}"
    if not _DNS_LABEL.fullmatch(sandbox.sandbox_id) or not _DNS_LABEL.fullmatch(instance_label):
        return None
    return f"https://{instance_label}.{sandbox.domain}"


def _health_version(response: httpx.Response) -> Optional[str]:
    versions = response.headers.get_list("X-Envd-Version")
    if not response.is_success or len(versions) != 1:
        return None
    reported = envd_release(versions[0])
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


class _RouteConflict(ValueError):
    """A configured data address conflicts with the receipt. Never include the URL."""


def _check_routing(origin: Optional[str], direct: Optional[str], sandbox_id: str, domain: str,
                   *, inherited_direct: bool) -> tuple[bool, Optional[str]]:
    """Recognize E2B port routes while permitting an explicitly trusted custom gateway."""
    if not _header_text(sandbox_id):
        return False, direct
    expected = f"{ConnectionConfig.envd_port}-{sandbox_id.lower()}"
    domain = domain.lower().rstrip(".")
    host, _, receipt_port = domain.partition(":")
    host = host.rstrip(".")
    issued_domain = _REGIONAL_DOMAIN.fullmatch(host)
    region = issued_domain[1].removesuffix("-vpc") if issued_domain else None
    matched = False
    for name, url in (("envd_url", origin), ("envd_direct_url", direct)):
        if url is None:
            continue
        parsed = urlsplit(url)
        label, _, suffix = parsed.hostname.rstrip(".").partition(".")
        regional = _REGIONAL_DOMAIN.fullmatch(suffix)
        if regional:
            location = regional[1].removesuffix("-vpc")
            if region and region != location:
                raise _RouteConflict(f"{name} identifies a different region")
            region = location
        if not suffix or (suffix != host and not regional):
            continue
        if label == expected:
            port = parsed.netloc.partition(":")[2]
            matched = matched or (
                parsed.scheme == "https" and suffix == host and (port or "443") == (receipt_port or "443")
            )
        elif re.fullmatch(r"[0-9]+-[^.]+", label):
            raise _RouteConflict(f"{name} identifies a different instance or service port")
        elif name == "envd_direct_url" and label == "sandbox":
            # Signed files are consumed by external clients without the
            # sandbox routing headers. A shared E2B gateway cannot route them.
            if not inherited_direct:
                raise _RouteConflict("envd_direct_url requires an instance-specific file origin")
            direct = None
    return matched, direct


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
            request_timeout=options.request_timeout, logger=None if options.debug else options.logger, proxy=options.proxy or None,
            retries=options.retries,
        )
        self.api_key = None
        self._file_origin = direct

    def get_sandbox_direct_url(self, sandbox_id: str, sandbox_domain: str) -> str:
        # The public URL helpers gate missing origins before calling E2B.
        return self._file_origin or ""


_Native = TypeVar("_Native", NativeSandbox, NativeAsyncSandbox)


class _DiagnosticsTransport:
    def __init__(self, pool, settings):
        self.pool = pool
        self.settings = settings

    def execute_sync(self, request):
        response = self.pool.execute_sync(request)
        log_http(self.settings, request.method, urlsplit(request.url).hostname, response.status)
        return response

    async def execute(self, request):
        response = await self.pool.execute(request)
        log_http(self.settings, request.method, urlsplit(request.url).hostname, response.status)
        return response


def _configure_files(filesystem, version: Version) -> None:
    # ListDir uses protobuf's uint32 default. E2B encodes it via depth=None.
    list_dir = filesystem.list

    @wraps(list_dir)
    def list_entries(path, depth=1, *args, **kwargs):
        return list_dir(path, None if type(depth) is int and depth == 0 else depth, *args, **kwargs)

    @wraps(list_dir)
    async def async_list_entries(*args, **kwargs):
        return await list_entries(*args, **kwargs)

    filesystem.list = async_list_entries if isinstance(filesystem, AsyncFilesystem) else list_entries

    # In a multipart batch envd only has the MIME filename. HTTPX turns a
    # quote into literal %22 (and similarly for controls), colliding with
    # real percent names. Single uploads carry an unambiguous path query.
    write = filesystem.write_files

    def split(files, user=None, request_timeout=None, gzip=False, use_octet_stream=None, metadata=None):
        if len(files) < 2 or not any(re.search(r'["\x00-\x1f]', item["path"]) for item in files):
            return False
        if version < ENVD_OCTET_STREAM_UPLOAD:
            return True
        if use_octet_stream is None:
            use_octet_stream = any(not isinstance(item["data"], (str, bytes)) for item in files)
        return not (gzip or use_octet_stream)

    @wraps(write)
    def sync_write(files, *args, **kwargs):
        if not split(files, *args, **kwargs):
            return write(files, *args, **kwargs)
        return [row for item in files for row in write([item], *args, **kwargs)]

    @wraps(write)
    async def async_write(files, *args, **kwargs):
        if not split(files, *args, **kwargs):
            return await write(files, *args, **kwargs)
        return [row for item in files for row in await write([item], *args, **kwargs)]

    filesystem.write_files = async_write if isinstance(filesystem, AsyncFilesystem) else sync_write


def _configure_envd_transports(native: _Native, origin: str, settings: ConnectionOptions) -> None:
    direct_connection = settings.proxy == ""
    route = urlsplit(origin)
    label, _, domain = route.hostname.rstrip(".").partition(".")
    regional_stream = (
        route.scheme == "https" and route.port in (None, 443)
        and label == f"{ConnectionConfig.envd_port}-{native.sandbox_id.lower()}"
        and _REGIONAL_DOMAIN.fullmatch(domain)
    )
    if not (direct_connection or regional_stream or settings.debug):
        return

    if isinstance(native, NativeAsyncSandbox):
        api, rpc, client_type = client_async, async_rpc, AsyncHTTPClient
    else:
        api, rpc, client_type = client_sync, sync_rpc, SyncHTTPClient
    config = native.connection_config
    shard = envd_pool_shard(config)
    proxy = DIRECT_CONNECTION if direct_connection else proxy_to_config(config.proxy)
    if direct_connection:
        # These clients are newly constructed for this handle; the upstream pools
        # are immutable and shared. Keep the streamed download's idle-read limit.
        native._envd_api._transport = api.get_httpx_transport(proxy, pool_shard=shard)
        native.files._envd_api_streaming._transport = api.get_httpx_transport(proxy, READ_TIMEOUT, pool_shard=shard)
    if settings.debug:
        def received(response):
            log_response(settings, response)

        async def received_async(response):
            received(response)
        hook = received_async if isinstance(native, NativeAsyncSandbox) else received
        for http in (native._envd_api, native.files._envd_api_streaming):
            http.event_hooks["response"].append(hook)

    def rpc_client(http2):
        pool = rpc.get_pyqwest_transport(proxy, http2=http2, pool_shard=shard)
        if settings.debug:
            pool = _DiagnosticsTransport(pool, settings)
        return client_type(rpc.PlainHTTPErrorTransport(pool))

    direct_rpc = rpc_client(True) if direct_connection or settings.debug else None
    # An open regional output stream can stall concurrent requests on the same
    # HTTP/2 connection. Keep E2B's ordinary RPC and stream pools independent.
    stream_rpc = rpc_client(False) if regional_stream else None
    for component in (native.commands, native.pty, native.files):
        client = component._rpc
        normal = direct_rpc or client._http_client
        client._http_client = (SimpleNamespace(get=normal.get, post=normal.post, stream=stream_rpc.stream)
                               if stream_rpc is not None else normal)


@dataclass(frozen=True, repr=False)
class _Binding(Generic[_Native]):
    result: SandboxConnectionResult
    sandbox: SandboxConnectionInfo
    native: Optional[_Native]
    version: Optional[Version]
    api_url: Optional[str]
    direct_url: Optional[str]
    port_route_confirmed: bool
    missing: tuple[str, ...]
    options: ConnectionOptions
    session: object = None

    def require_native(self) -> _Native:
        if self.native is None:
            raise DataConnectionUnavailable(self.sandbox.sandbox_id, self.missing)
        return self.native


class _ConnectionMethods(Generic[_Native]):
    _native_type: Optional[type[_Native]] = None
    _uses_envd = False
    _binding: _Binding[_Native]

    def _bind_data(
        self,
        connection: SandboxConnectionResult,
        *,
        port_route_confirmed: Optional[bool] = None,
        envd_version: Optional[str] = None,
        envd_url: Optional[str] = None,
        envd_direct_url: Optional[str] = None,
        options: Optional[ConnectionOptions] = None,
    ) -> None:
        """Swap complete snapshots on reconnect; existing native subobjects keep theirs."""
        if not isinstance(connection, SandboxConnectionResult):
            raise TypeError("connection must be a POP SandboxConnectionResult")
        settings = options or active(getattr(getattr(self, "_client", None), "_connection_defaults", None))
        sandbox = connection.sandbox
        if not self._uses_envd:
            self._binding = _Binding(
                connection, sandbox, None, None, None, None, bool(port_route_confirmed), (), settings,
            )
            return
        envd_url = settings.envd_url or settings.sandbox_url or envd_url
        envd_direct_url = settings.envd_direct_url or settings.sandbox_url or envd_direct_url
        envd_version = envd_version or settings.envd_version
        token = sandbox.access_token
        origin = _origin(envd_url, "envd_url")
        direct = _origin(envd_direct_url, "envd_direct_url")
        try:
            version = Version(envd_release(envd_version)) if envd_version is not None else None
        except InvalidVersion:
            # An unfamiliar server build string remains on the receipt. Use
            # the caller's validated override or discover the version as usual.
            version = Version(settings.envd_version) if settings.envd_version else None

        sandbox_id = sandbox.sandbox_id
        domain = sandbox.domain if _header_text(sandbox.domain) else ""
        matched, direct = _check_routing(
            origin, direct, sandbox_id, domain,
            inherited_direct=bool(settings.sandbox_url and not settings.envd_direct_url),
        )
        # Only an offline receipt needs to establish its route from the supplied origins.
        if port_route_confirmed is None:
            port_route_confirmed = matched
        missing = tuple(
            key for key, available in (
                ("sandbox_id", _header_text(sandbox_id)),
                ("access_token", _header_text(token)),
                ("envd_version", version is not None),
                ("envd_url", origin is not None),
            ) if not available
        )
        native = None
        if not missing and self._native_type is not None:
            headers = {
                "E2b-Sandbox-Id": sandbox_id,
                "E2b-Sandbox-Port": str(ConnectionConfig.envd_port),
            }
            if _header_text(token):
                headers["X-Access-Token"] = token
            else:
                token = None
            # E2B otherwise reads its default domain from the process environment.
            config = _DataConfig(origin=origin, direct=direct, domain=domain or urlsplit(origin).hostname,
                                 headers=headers, options=settings)
            native = self._native_type(
                sandbox_id=sandbox_id,
                sandbox_domain=domain,
                envd_version=version,
                envd_access_token=token,
                traffic_access_token=None,
                connection_config=config,
            )
            native._git = AsyncGit(native.commands) if isinstance(native, NativeAsyncSandbox) else Git(native.commands)
            _configure_files(native.files, version)
            _configure_envd_transports(native, origin, settings)

        self._binding = _Binding(
            connection, sandbox, native, version, origin, direct, port_route_confirmed, missing, settings,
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

    def _health_request(self) -> Optional[httpx.Request]:
        binding = self._binding
        if binding.missing != ("envd_version",):
            return None
        headers = {"X-Access-Token": binding.sandbox.access_token}
        if binding.options.sandbox_url or binding.options.envd_url:
            headers.update({"E2b-Sandbox-Id": binding.sandbox.sandbox_id, "E2b-Sandbox-Port": str(ConnectionConfig.envd_port)})
        if agent := binding.options.api_headers.get("user-agent"):
            headers["User-Agent"] = agent
        return httpx.Request("GET", f"{binding.api_url}/health", headers=headers)

    def _bind_health_version(self, response: httpx.Response) -> None:
        version = _health_version(response)
        if version is not None:
            binding = self._binding
            self._bind_data(binding.result, envd_version=version, envd_url=binding.api_url,
                            envd_direct_url=binding.direct_url, options=binding.options,
                            port_route_confirmed=binding.port_route_confirmed)

    def get_host(self, port: int) -> str:
        binding = self._binding
        if not binding.port_route_confirmed:
            raise DataConnectionUnavailable(binding.sandbox.sandbox_id, ("port_route",))
        if binding.native is not None:
            return binding.native.get_host(port)
        # Computing an established hostname still works without an envd token or version.
        sandbox = binding.sandbox
        return f"{port}-{sandbox.sandbox_id}.{sandbox.domain}"


class _SyncConnection(SandboxMetricsMethods, _ConnectionMethods[NativeSandbox]):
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


class _AsyncConnection(AsyncSandboxMetricsMethods, _ConnectionMethods[NativeAsyncSandbox]):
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


class _DataMethods(_ConnectionMethods[_Native]):
    _uses_envd = True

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
        config.proxy = self._binding.options.proxy
        config.logger = self._binding.options.logger
        return config

    @property
    def _native(self) -> _Native:
        return self._binding.require_native()

    def _file_client(self) -> SandboxBase:
        binding = self._binding
        direct = binding.direct_url
        if direct is None:
            raise DataConnectionUnavailable(self.sandbox_id, ("envd_direct_url",))
        if binding.native is not None:
            return binding.native
        missing = tuple(key for key in binding.missing if key != "envd_url")
        if missing:
            raise DataConnectionUnavailable(self.sandbox_id, missing)
        # SandboxBase signs locally without creating command or filesystem clients.
        token = binding.sandbox.access_token
        return SandboxBase(
            sandbox_id=self.sandbox_id, sandbox_domain=self.sandbox_domain,
            envd_version=binding.version, envd_access_token=token if _header_text(token) else None,
            connection_config=_DataConfig(origin=direct, direct=direct, domain=urlsplit(direct).hostname,
                                          headers={}, options=binding.options),
        )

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


class SandboxData(_SyncConnection, _DataMethods[NativeSandbox]):
    _native_type = NativeSandbox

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
        return self.files.read("/etc/mcp-gateway/.token", user="root")

    def is_running(self, request_timeout: Optional[float] = None) -> bool:
        return self._native.is_running(request_timeout)


class AsyncSandboxData(_AsyncConnection, _DataMethods[NativeAsyncSandbox]):
    _native_type = NativeAsyncSandbox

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
        return await self.files.read("/etc/mcp-gateway/.token", user="root")

    async def is_running(self, request_timeout: Optional[float] = None) -> bool:
        return await self._native.is_running(request_timeout)
