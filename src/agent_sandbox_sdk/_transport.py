"""Signed POP wire calls shared by the current-service and target-service builds."""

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

from . import _version
from ._common import UNSET
from ._schema_data import OPERATIONS


_API_VERSION = "2026-08-20"
_ALGORITHM = "ACS3-HMAC-SHA256"
_DEFAULT_TIMEOUT = httpx.Timeout(10.0, connect=5.0)
_HEADER_NAME = re.compile(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+")
_RESERVED_HEADERS = {
    "authorization", "proxy-authorization", "host", "cookie", "content-type",
    "content-length", "transfer-encoding", "connection", "x-api-key",
    "x-access-token", "e2b-traffic-access-token", "x-acs-action", "x-acs-version",
    "x-acs-date", "x-acs-security-token", "x-acs-accesskey-id", "x-acs-bearer-token",
    "x-acs-credentials-provider", "x-acs-zero-trust-idtoken", "x-acs-ram-auth-context",
}
_PREVIEW_LIMITS = {
    "createSandbox": "the current E2B create API uses an API key and records an E2B creation source",
    "listSandboxesV2": "the current list API has a different Team authorization, filtering and cursor contract",
    "getSandboxV2": "the current E2B lookup does not authorize the requested POP Team/resource",
    "deleteSandbox": "the current E2B delete API cannot enforce the POP Team/resource permission",
    "updateSandbox": "the current endpoints cannot enforce POP ownership and perform this update atomically",
    "pauseSandbox": "the current E2B pause API does not enforce the POP creation-source condition",
    "connectSandbox": "the current E2B connect API cannot enforce the POP source and renewal contract",
    "allocateSandboxL4Endpoint": "the current public contract has no equivalent POP L4 allocation operation",
    "createTemplateV2": "the current create API cannot return the required complete template and plan",
    "getTemplateV2": "the current get API lacks the target resource-level RAM scope and required plan",
    "listTemplatesV2": "the current list API lacks the target resource-level RAM scope and plan projection",
    "deleteTemplateV2": "the current delete contract does not establish the required scoped RAM and reference checks",
    "updateTemplateV2": "the current PUT cannot reproduce the scoped PATCH, null clearing and changed-field response",
}


class PreviewUnsupportedError(ValueError):
    """The current service cannot perform this public operation with its required semantics."""

    def __init__(self, operation_id: str):
        self.operation_id = operation_id
        self.reason = _PREVIEW_LIMITS[operation_id]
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


def _query_pairs(operation_id: str, query: dict) -> list[tuple[str, str]]:
    pairs = []
    for key, value in sorted(query.items()):
        if operation_id == "listSandboxesV2" and key == "state":
            # OpenAPI form/explode=true. Repeating state= preserves filter values.
            pairs.extend((key, item) for item in value)
        elif isinstance(value, (list, dict, bool)):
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
    return response.status_code, dict(response.headers), payload


class Transport:
    def __init__(self, endpoint: str, credential: CredentialClient | None = None):
        self._endpoint = _endpoint_url(endpoint)
        self._credential = CredentialClient() if credential is None else credential

    def _prepare(self, operation_id, path, query, body, headers):
        operation = OPERATIONS[operation_id]
        if not _version.TARGET_API and operation_id in _PREVIEW_LIMITS:
            raise PreviewUnsupportedError(operation_id)
        pathname = operation["path"].format_map({k: _path_segment(v) for k, v in path.items()})
        pairs = _query_pairs(operation_id, query)
        encoded_query = urlencode(pairs, quote_via=quote, safe="~").encode("ascii")
        url = self._endpoint.copy_with(raw_path=pathname.encode("ascii") + (b"?" + encoded_query if pairs else b""))
        outgoing = _headers(headers)
        outgoing.update({"x-acs-action": operation_id, "x-acs-version": _API_VERSION})
        content = None
        if body is not UNSET:
            content = json.dumps(body, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
            outgoing["content-type"] = "application/json; charset=utf-8"
        return httpx.Request(operation["method"], url, headers=outgoing, content=content), pairs

    def request(self, operation_id, *, path, query, body, headers, request_timeout):
        request, pairs = self._prepare(operation_id, path, query, body, headers)
        timeout = _client_timeout(request_timeout)
        _authorize(request, pairs, self._credential.get_credential())
        with httpx.Client(timeout=timeout, follow_redirects=False) as client:
            return _result(client.send(request))

    async def request_async(self, operation_id, *, path, query, body, headers, request_timeout):
        request, pairs = self._prepare(operation_id, path, query, body, headers)
        timeout = _client_timeout(request_timeout)
        _authorize(request, pairs, await self._credential.get_credential_async())
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
            return _result(await client.send(request))
