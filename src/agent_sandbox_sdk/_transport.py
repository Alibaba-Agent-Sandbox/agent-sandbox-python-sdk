"""Signed POP wire calls shared by the current-service and target-service builds."""

from __future__ import annotations

import asyncio
import ipaddress
import json
import logging
import math
import re
from contextlib import AsyncExitStack, contextmanager
from contextvars import ContextVar
from typing import Any
from urllib.parse import quote, urlencode, urlsplit

import httpx
from alibabacloud_credentials.client import Client as CredentialClient
from alibabacloud_credentials.exceptions import CredentialException
from alibabacloud_tea_openapi.utils import Utils
from darabonba.request import DaraRequest

from ._common import UNSET
from ._connection_options import active, http_options, log_response, send_control, send_control_async
from ._schema_data import OPERATIONS as PUBLIC_OPERATIONS
from ._native_schema import OPERATIONS


_API_VERSION = "2026-08-20"
_TEAM_KEY_ONLY = object()
_ALGORITHM = "ACS3-HMAC-SHA256"
_DEFAULT_TIMEOUT = httpx.Timeout(10.0, connect=5.0)
_HEADER_NAME = re.compile(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+")
_RESERVED_HEADERS = {
    "authorization", "proxy-authorization", "host", "cookie", "content-type",
    "content-length", "transfer-encoding", "connection", "x-api-key",
    "x-access-token", "e2b-traffic-access-token", "e2b-sandbox-id", "e2b-sandbox-port", "x-acs-action", "x-acs-version",
    "x-acs-date", "x-acs-security-token", "x-acs-accesskey-id", "x-acs-bearer-token",
    "x-acs-credentials-provider", "x-acs-zero-trust-idtoken", "x-acs-ram-auth-context",
}


class PreviewUnsupportedError(ValueError):
    """The current service cannot perform this public operation with its required semantics."""

    def __init__(self, operation_id: str, reason: str | None = None):
        self.operation_id = operation_id
        self.reason = reason or "the current service cannot represent this operation"
        super().__init__(f"{operation_id} is unavailable in preview: {self.reason}.")


def _endpoint_url(endpoint: str) -> httpx.URL:
    if not isinstance(endpoint, str) or not endpoint:
        raise ValueError("endpoint must be a nonempty POP endpoint")
    if not endpoint.isprintable() or any(ch in endpoint for ch in (" ", "?", "#", "\\")):
        raise ValueError("endpoint must be a POP origin")
    try:
        parsed = urlsplit(endpoint if "://" in endpoint else f"https://{endpoint}")
        parsed.port
    except ValueError:
        raise ValueError("invalid POP endpoint host or port") from None
    if (not parsed.hostname or parsed.username is not None or parsed.password is not None
            or parsed.query or parsed.fragment or parsed.path not in ("", "/")):
        raise ValueError("endpoint must contain only a scheme, host and optional port")
    if parsed.scheme != "https":
        try:
            loopback = ipaddress.ip_address(parsed.hostname).is_loopback
        except ValueError:
            loopback = parsed.hostname.lower() == "localhost"
        if parsed.scheme != "http" or not loopback:
            raise ValueError("POP credentials require HTTPS outside loopback")
    return httpx.URL(parsed.geturl())


def _path_segment(value: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError("POP path identifiers must be nonempty strings")
    if value in (".", ".."):
        return "%2E" * len(value)
    return quote(value, safe="")


def _query_params(query: dict) -> dict[str, str]:
    params = {}
    for key, value in sorted(query.items()):
        if isinstance(value, (list, dict, bool)):
            params[key] = json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        else:
            params[key] = str(value)
    return params


def _headers(additional: dict | None) -> dict[str, str]:
    result = {}
    for name, value in (additional or {}).items():
        if not isinstance(name, str) or not _HEADER_NAME.fullmatch(name):
            raise ValueError("invalid POP request header name")
        if not isinstance(value, str) or not value.isascii() or value != value.strip(" \t") or any(
            (ord(ch) < 32 and ch != "\t") or ord(ch) == 127 for ch in value
        ):
            raise ValueError("invalid POP request header value")
        key = name.lower()
        if key in _RESERVED_HEADERS or key.startswith(("x-acs-signature-", "x-acs-content-")) or key in result:
            raise ValueError("conflicting or reserved POP request header")
        result[key] = value
    return result


def _client_timeout(seconds: float | None):
    if seconds is None:
        return _DEFAULT_TIMEOUT
    if isinstance(seconds, bool) or not isinstance(seconds, (float, int)) or not math.isfinite(seconds) or seconds < 0:
        raise ValueError("request_timeout must be a finite nonnegative number of seconds")
    return None if seconds == 0 else seconds


class _CredentialLookupFailed(CredentialException):
    """The credential provider failed before the POP request could be sent."""


class _MissingSigningCredential(ValueError):
    """A credential provider returned no usable signing key."""


# Only the automatic creator owns this callback. Consume it at the first
# matching transport entry so an unrelated failure inside send cannot release it.
_release_unsent_key = ContextVar("agent_sandbox_release_unsent_key", default=None)


@contextmanager
def _before_pop_send(operation_id):
    release = _release_unsent_key.get() if operation_id == "CreateApiKey" else None
    if release is not None:
        _release_unsent_key.set(None)
    try:
        yield
    except (_CredentialLookupFailed, _MissingSigningCredential, asyncio.CancelledError):
        if release is not None:
            release()
        raise


_credential_lookup_active = ContextVar("agent_sandbox_credential_lookup", default=False)


def _safe_credential_log(record):
    # The pinned provider logs URI responses and tracebacks before raising. Leave
    # other callers of these libraries alone, including concurrent tasks.
    if _credential_lookup_active.get():
        record.msg = "POP credential provider diagnostic"
        record.args = ()
        record.exc_info = record.exc_text = record.stack_info = None
    return True


for _provider_logger in ("credentials", "alibabacloud-tea", "urllib3.connectionpool"):
    logging.getLogger(_provider_logger).addFilter(_safe_credential_log)


@contextmanager
def _credential_lookup():
    scope = _credential_lookup_active.set(True)
    try:
        yield
    except Exception as exc:
        failure = _CredentialLookupFailed("Could not obtain RAM credentials for the POP request")
        failure.provider_error = exc
        raise failure from None
    finally:
        _credential_lookup_active.reset(scope)


def _authorize(request: httpx.Request, query: dict[str, str], credential) -> None:
    if credential is None or not credential.access_key_id or not credential.access_key_secret:
        raise _MissingSigningCredential("POP requires an access-key or temporary role credential")
    payload_hash = Utils.hash(request.content, _ALGORITHM).hex()
    signed_headers = dict(request.headers)
    # Only the application headers and POP-required fields belong to the signature.
    # httpx owns framing and may omit or rewrite Content-Length on HTTP/2.
    signed_headers.pop("content-length", None)
    signed_headers.update({
        "x-acs-date": Utils.get_timestamp(),
        "x-acs-signature-nonce": Utils.get_nonce(),
        "x-acs-content-sha256": payload_hash,
    })
    if credential.security_token:
        signed_headers["x-acs-accesskey-id"] = credential.access_key_id
        signed_headers["x-acs-security-token"] = credential.security_token
    if credential.provider_name:
        signed_headers["x-acs-credentials-provider"] = credential.provider_name

    canonical = DaraRequest()
    canonical.method = request.method
    canonical.pathname = request.url.raw_path.partition(b"?")[0].decode("ascii")
    canonical.headers = signed_headers
    canonical.query = query
    authorization = Utils.get_authorization(
        canonical, _ALGORITHM, payload_hash, credential.access_key_id, credential.access_key_secret
    )
    request.headers.update(signed_headers)
    request.headers["Authorization"] = authorization


def _result(response: httpx.Response) -> tuple[int, dict[str, str], Any]:
    if not response.content:
        payload = UNSET
    else:
        try:
            payload = response.json()
        except (ValueError, UnicodeDecodeError):
            # Preserve status and headers for non-JSON gateway errors. The public
            # decoder rejects non-JSON successful envelopes as a contract error.
            payload = response.content
    return response.status_code, response.headers, payload


class Transport:
    def __init__(self, endpoint: str, credential: CredentialClient | None = None):
        self.connection_options = None
        self.api_client = None
        self._endpoint = _endpoint_url(endpoint)
        self._credential = CredentialClient() if credential is None else credential

    def _operation(self, operation_id):
        if operation_id == "ListSandboxes":
            return {"method": "GET", "path": "/pop/2026-08-20/sandboxes"}
        operation = PUBLIC_OPERATIONS.get(operation_id, {})
        if operation.get("api_version"):
            return operation
        return OPERATIONS[operation_id]

    def _prepare(self, operation_id, path, query, body, headers):
        if self._credential is _TEAM_KEY_ONLY:
            raise _MissingSigningCredential(f"{operation_id} requires RAM credentials; pass credential to with_options")
        operation = self._operation(operation_id)
        if operation_id != "ListSandboxes" and not operation.get("api_version"):
            from ._control import validate_native_request
            validate_native_request(operation_id, path, query, body)
        pathname = operation["path"].format_map({k: _path_segment(v) for k, v in path.items()})
        query_params = _query_params(query)
        encoded_query = urlencode(query_params, quote_via=quote, safe="~").encode("ascii")
        url = self._endpoint.copy_with(raw_path=pathname.encode("ascii") + (b"?" + encoded_query if query_params else b""))
        outgoing = _headers(headers)
        outgoing.update({"x-acs-action": operation_id, "x-acs-version": _API_VERSION})
        content = None
        if body is not UNSET:
            content = json.dumps(body, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
            outgoing["content-type"] = "application/json; charset=utf-8"
        return httpx.Request(operation["method"], url, headers=outgoing, content=content), query_params

    def _configured_client(self, request, limit, *, asynchronous=False):
        if self.api_client is not None:
            client = self.api_client._prepare(request, limit, asynchronous=asynchronous)
            if active(self.connection_options).proxy is None:
                return client
        return None

    def _retry_window(self, origin, timeout, *, asynchronous=False):
        if (timeout is not None or not active(self.connection_options).retries
                or self.api_client is None or not self.api_client._matches(origin)):
            return None
        limits = self.api_client._get(asynchronous).timeout.as_dict().values()
        return min((limit for limit in limits if limit is not None), default=60.0)

    def _direct_result(self, response, *, asynchronous=False):
        if self.api_client is not None and self.api_client._matches(response.request.url):
            # The proxy override owns the connection. The originating API client's
            # session still receives same-origin Set-Cookie updates.
            self.api_client._get(asynchronous).cookies.extract_cookies(response)
        return _result(response)

    def _configured_result(self, response):
        log_response(active(self.connection_options), response)
        return _result(response)

    def request(self, operation_id, *, path, query, body, headers, request_timeout):
        def send(limit):
            request, query_params = self._prepare(operation_id, path, query, body, headers)
            timeout = _client_timeout(limit)
            client = self._configured_client(request, limit)
            with _before_pop_send(operation_id):
                with _credential_lookup():
                    credential = self._credential.get_credential()
                _authorize(request, query_params, credential)
            if client is not None:
                return self._configured_result(client.send(request, auth=None, follow_redirects=False))
            with httpx.Client(timeout=timeout, follow_redirects=False, **http_options(self.connection_options)) as client:
                return self._direct_result(client.send(request))

        return send_control(
            operation_id, request_timeout, send, method=self._operation(operation_id)["method"],
            settings=self.connection_options, retry_window=self._retry_window(self._endpoint, request_timeout),
        )

    async def request_async(self, operation_id, *, path, query, body, headers, request_timeout):
        async def send(limit):
            request, query_params = self._prepare(operation_id, path, query, body, headers)
            timeout = _client_timeout(limit)
            client = self._configured_client(request, limit, asynchronous=True)
            send_options = {} if client is None else {"auth": None, "follow_redirects": False}
            async with AsyncExitStack() as stack:
                with _before_pop_send(operation_id):
                    with _credential_lookup():
                        credential = await self._credential.get_credential_async()
                    _authorize(request, query_params, credential)
                    if client is None:
                        client = await stack.enter_async_context(httpx.AsyncClient(timeout=timeout, follow_redirects=False, **http_options(self.connection_options, asynchronous=True)))
                response = await client.send(request, **send_options)
                return self._configured_result(response) if send_options else self._direct_result(response, asynchronous=True)

        return await send_control_async(
            operation_id, request_timeout, send, method=self._operation(operation_id)["method"],
            settings=self.connection_options, retry_window=self._retry_window(self._endpoint, request_timeout, asynchronous=True),
        )
