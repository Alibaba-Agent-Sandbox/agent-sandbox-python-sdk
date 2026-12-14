"""Signed POP requests for the 2026-12-15 control API."""

from __future__ import annotations

import ipaddress
import json
import math
import re
from typing import Any
from urllib.parse import quote, urlencode, urlsplit

import httpx
from alibabacloud_credentials.client import Client as CredentialClient
from alibabacloud_tea_openapi.utils import Utils, get_canonicalized_headers, signature_method
from darabonba.request import DaraRequest

from ._common import UNSET
from ._connection_options import active, http_options, log_response, send_control, send_control_async
from ._schema_data import OPERATIONS


_API_VERSION = "2026-12-15"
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
    """A preview-only exception retained for clients that handle both SDK versions."""


def _endpoint_url(endpoint: str | None) -> httpx.URL:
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


def _same_origin(first, second):
    if first is None or second is None:
        return False
    return (first.scheme, first.host, first.port) == (second.scheme, second.host, second.port)


def _path_segment(value: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError("POP path identifiers must be nonempty strings")
    if value in (".", ".."):
        return "%2E" * len(value)
    return quote(value, safe="")


def _query_pairs(operation_id: str, query: dict) -> list[tuple[str, str]]:
    pairs = []
    encoding = OPERATIONS[operation_id].get("query_encoding", {})
    for key, value in sorted(query.items()):
        if value is None:
            # A nullable cursor starts a new listing. There is no JSON null on a URL.
            continue
        if encoding.get(key) == "repeat":
            pairs.extend((key, item) for item in value)
        elif encoding.get(key) == "json" or isinstance(value, bool):
            pairs.append((key, json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)))
        else:
            pairs.append((key, str(value)))
    return pairs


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


def _authorize(request: httpx.Request, pairs: list[tuple[str, str]], credential) -> None:
    if not credential.access_key_id or not credential.access_key_secret:
        raise ValueError("POP requires an access-key or temporary role credential")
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
    canonical.query = dict(pairs)
    if len(canonical.query) == len(pairs):
        authorization = Utils.get_authorization(
            canonical, _ALGORITHM, payload_hash, credential.access_key_id, credential.access_key_secret
        )
    else:
        # The generic POP client accepts a dict and loses repeated query keys.
        # Use the same official signing primitives on the exact transmitted query.
        head, names = get_canonicalized_headers(signed_headers)
        query_string = request.url.query.decode("ascii")
        canonical_request = "\n".join((request.method, canonical.pathname, query_string, head, names, payload_hash))
        string_to_sign = _ALGORITHM + "\n" + Utils.hash(canonical_request.encode(), _ALGORITHM).hex()
        signature = signature_method(credential.access_key_secret, string_to_sign, _ALGORITHM).hex()
        authorization = f"{_ALGORITHM} Credential={credential.access_key_id},SignedHeaders={names},Signature={signature}"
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
    def __init__(self, endpoint: str | None, credential: CredentialClient | None = None, *, api_url: str | None = None):
        self.connection_options = None
        self.api_client = None
        self._endpoint = _endpoint_url(endpoint if endpoint is not None else api_url)
        if endpoint is not None and api_url is not None and not _same_origin(self._endpoint, _endpoint_url(api_url)):
            raise ValueError("endpoint and api_url must identify the same POP origin")
        self._credential = CredentialClient() if credential is None else credential

    def _prepare(self, operation_id, path, query, body, headers):
        operation = OPERATIONS[operation_id]
        pathname = operation["path"].format_map({k: _path_segment(v) for k, v in path.items()})
        pairs = _query_pairs(operation_id, query)
        encoded_query = urlencode(pairs, quote_via=quote, safe="~").encode("ascii")
        url = self._endpoint.copy_with(raw_path=pathname.encode("ascii") + (b"?" + encoded_query if pairs else b""))
        outgoing = _headers(headers)
        outgoing.update({"x-acs-action": operation_id, "x-acs-version": operation.get("api_version", _API_VERSION)})
        content = None
        if body is not UNSET:
            content = json.dumps(body, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
            outgoing["content-type"] = "application/json; charset=utf-8"
        return httpx.Request(operation["method"], url, headers=outgoing, content=content), pairs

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
            request, pairs = self._prepare(operation_id, path, query, body, headers)
            timeout = _client_timeout(limit)
            client = self._configured_client(request, limit)
            _authorize(request, pairs, self._credential.get_credential())
            if client is not None:
                return self._configured_result(client.send(request, auth=None, follow_redirects=False))
            with httpx.Client(timeout=timeout, follow_redirects=False, **http_options(self.connection_options)) as client:
                return self._direct_result(client.send(request))

        return send_control(
            operation_id, request_timeout, send, method=OPERATIONS[operation_id]["method"],
            settings=self.connection_options, retry_window=self._retry_window(self._endpoint, request_timeout),
        )

    async def request_async(self, operation_id, *, path, query, body, headers, request_timeout):
        async def send(limit):
            request, pairs = self._prepare(operation_id, path, query, body, headers)
            timeout = _client_timeout(limit)
            client = self._configured_client(request, limit, asynchronous=True)
            _authorize(request, pairs, await self._credential.get_credential_async())
            if client is not None:
                return self._configured_result(await client.send(request, auth=None, follow_redirects=False))
            async with httpx.AsyncClient(timeout=timeout, follow_redirects=False, **http_options(self.connection_options, asynchronous=True)) as client:
                return self._direct_result(await client.send(request), asynchronous=True)

        return await send_control_async(
            operation_id, request_timeout, send, method=OPERATIONS[operation_id]["method"],
            settings=self.connection_options, retry_window=self._retry_window(self._endpoint, request_timeout, asynchronous=True),
        )
