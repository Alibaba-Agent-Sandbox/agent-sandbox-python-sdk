"""Client and per-instance transport options for control and envd."""
from __future__ import annotations

import asyncio
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field, replace
from logging import Logger
import logging
import time

import httpx
from e2b.retry import parse_retry_after, resolve_max_retries
from packaging.version import InvalidVersion, Version


def envd_release(value: str) -> str:
    # The same instance reports this build in /health and 0.6.1 at creation.
    return "0.6.1" if value == "0.6.1-microsandbox-20260602" else value


@dataclass(frozen=True, repr=False)
class ConnectionOptions:
    request_timeout: float | None = None
    api_headers: dict[str, str] = field(default_factory=dict)
    proxy: str | None = None
    logger: Logger | None = None
    debug: bool = False
    retries: int = 0
    retries_explicit: bool = False
    sandbox_url: str | None = None
    envd_url: str | None = None
    envd_direct_url: str | None = None
    envd_version: str | None = None

    def override(self, values):
        from ._data import _origin
        from ._transport import _client_timeout, _headers

        changes = {key: values[key] for key in (
            "request_timeout", "proxy", "logger", "debug", "retries", "sandbox_url", "envd_url", "envd_direct_url", "envd_version"
        ) if values.get(key) is not None}
        if "debug" in changes and not isinstance(changes["debug"], bool):
            raise ValueError("debug must be a bool")
        if "retries" in changes:
            resolve_max_retries(changes["retries"])
            changes["retries_explicit"] = True
        if changes.get("envd_version"):
            try:
                changes["envd_version"] = envd_release(changes["envd_version"])
                Version(changes["envd_version"])
            except (InvalidVersion, TypeError):
                raise ValueError("envd_version must be a valid version") from None
        if "request_timeout" in changes:
            _client_timeout(changes["request_timeout"])
        for key in ("sandbox_url", "envd_url", "envd_direct_url"):
            # An explicit reset must survive derived views, including an injected ApiClient.
            if key in changes and not (key == "sandbox_url" and changes[key] == ""):
                changes[key] = _origin(changes[key], key)
        if values.get("api_headers") is not None:
            changes["api_headers"] = {**self.api_headers, **_headers(values["api_headers"])}
        return replace(self, **changes)


# Reset on exit even when an asynchronous operation is cancelled. An existing handle
# carries its own choices through a reconnect while a fresh class call uses the client.
_active = ContextVar("sandbox_transport_options", default=None)
_previous = ContextVar("sandbox_reconnect_options", default=None)


def active(default=None):
    scope = _active.get()
    if scope is not None and (default is None or default is scope[0]):
        return scope[1]
    return default or ConnectionOptions()


@contextmanager
def bound_control(client, options):
    """Keep per-instance defaults active for the duration of a control call."""
    token = _active.set((client._connection_defaults, options))
    try:
        yield
    finally:
        _active.reset(token)


@contextmanager
def reconnect(client, options):
    token = _previous.set((client, options))
    try:
        yield
    finally:
        _previous.reset(token)


@contextmanager
def call_options(client, arguments):
    scope = _previous.get()
    previous = scope[1] if scope is not None and scope[0] is client else None
    options = (previous or client._connection_defaults).override(arguments)
    if previous is not None:
        # request_timeout on an existing instance limits this control call only.
        options = replace(options, request_timeout=previous.request_timeout)
    token = _active.set((client._connection_defaults, options))
    consumed = _previous.set(None)
    try:
        yield
    finally:
        _previous.reset(consumed)
        _active.reset(token)


def http_options(default=None, *, asynchronous=False):
    settings = active(default)
    kwargs = {}
    if settings.proxy == "":
        kwargs["trust_env"] = False
        kwargs["verify"] = httpx.create_ssl_context(trust_env=True)
    elif settings.proxy is not None:
        kwargs["proxy"] = settings.proxy
    if settings.logger is not None or settings.debug:
        def received(response):
            log_response(settings, response)

        async def received_async(response):
            received(response)

        kwargs["event_hooks"] = {"response": [received_async if asynchronous else received]}
    return kwargs


def log_response(settings, response):
    log_http(settings, response.request.method, response.request.url.host, response.status_code)


def log_http(settings, method, host, status):
    logger = settings.logger
    if settings.debug:
        # Explicit diagnostics should work before the application configures logging.
        (logger or logging.getLogger("agent_sandbox_sdk.http")).warning(
            "%s %s returned HTTP %s", method, host, status)
    elif logger is not None:
        logger.debug("%s %s returned HTTP %s", method, host, status)


class _ControlRetry:
    def __init__(self, eligible, timeout, settings, retry_window):
        self.remaining = active(settings).retries if eligible else 0
        window = retry_window if retry_window is not None else (10 if timeout is None else timeout or 60)
        self.deadline = time.monotonic() + window

    def delay(self, response):
        status, headers, _ = response
        if status != 429 or not self.remaining:
            return None
        delay = parse_retry_after(headers.get("retry-after"))
        if delay is None or time.monotonic() + delay >= self.deadline:
            return None
        self.remaining -= 1
        return delay


def send_control(action, timeout, send, *, method=None, settings=None, retry_window=None):
    retry = _ControlRetry(method == "GET" or action == "ConnectSandbox", timeout, settings, retry_window)
    response = send(timeout)
    while (delay := retry.delay(response)) is not None:
        time.sleep(delay)
        remaining = retry.deadline - time.monotonic()
        if remaining <= 0:
            break
        response = send(remaining)
    return response


async def send_control_async(action, timeout, send, *, method=None, settings=None, retry_window=None):
    retry = _ControlRetry(method == "GET" or action == "ConnectSandbox", timeout, settings, retry_window)
    response = await send(timeout)
    while (delay := retry.delay(response)) is not None:
        await asyncio.sleep(delay)
        remaining = retry.deadline - time.monotonic()
        if remaining <= 0:
            break
        response = await send(remaining)
    return response
