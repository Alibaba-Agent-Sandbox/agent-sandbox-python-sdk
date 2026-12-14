"""Dispatch template operations to the current Sandbox service."""

from __future__ import annotations

import asyncio
from email.utils import parsedate_to_datetime
import time
import errno
import socket
import ssl

import httpx

from . import _models as models
from . import _preview_templates as native_template
from ._common import UNSET
from ._connection_options import active
from ._control import CloudApiError, CloudResponseContractError
from ._transport import _CredentialLookupFailed, _MissingSigningCredential, _client_timeout


class TemplateOperationError(Exception):
    """A single failed operation, with optional IDs and causes for reconciliation."""

    def __init__(self, template_id=None, *, remaining_template_ids=(), failed_template_id=None,
                 missing_sizes=(), creation_marker=None, causes=(), template_writes=()):
        self.template_id = template_id
        self.remaining_template_ids = tuple(remaining_template_ids)
        self.failed_template_id = failed_template_id
        self.missing_sizes = tuple(missing_sizes)
        self.creation_marker = creation_marker
        self.causes = tuple(causes)
        self.template_writes = tuple(template_writes)
        ids = [w.request_id for w in self.template_writes]
        ids.extend(exc.request_id for exc in self.causes if isinstance(exc, CloudApiError))
        self.request_ids = tuple(dict.fromkeys(value for value in ids if isinstance(value, str) and value))
        super().__init__(
            "could not confirm all template sizes. Check missing_sizes and template_writes"
            if self.missing_sizes else
            "template operation incomplete. Check failed_template_id, remaining_template_ids and causes"
        )


def _profile(member, status=UNSET):
    return models.TemplateProfileInfo(
        cpu=member["cpu"], memory_size=member["memory_size"], cloud_name=member["cloud_name"],
        template_id=member["template_id"] or UNSET, status=status)


def _was_rejected(exc):
    # A contract or transport error after submission cannot establish what happened.
    if isinstance(exc, (_CredentialLookupFailed, _MissingSigningCredential)):  # The POP request was never signed or sent.
        return True
    return (isinstance(exc, CloudApiError) and not isinstance(exc, CloudResponseContractError)
            and exc.status_code in {400, 401, 403, 404, 409, 413, 422, 429})


def _transient_read_error(exc):
    if isinstance(exc, CloudApiError):
        return not isinstance(exc, CloudResponseContractError) and exc.status_code in (429, 502, 503, 504)
    if isinstance(exc, httpx.TimeoutException):
        return True
    cause = exc
    while cause is not None:
        if isinstance(cause, ssl.SSLError):
            return False
        if isinstance(cause, socket.gaierror):
            return cause.errno == socket.EAI_AGAIN
        if isinstance(cause, OSError):
            return cause.errno in (errno.ECONNABORTED, errno.ECONNREFUSED, errno.ECONNRESET,
                                   errno.ENETUNREACH, errno.EHOSTUNREACH, errno.ETIMEDOUT, errno.EPIPE)
        cause = cause.__cause__
    return isinstance(exc, (httpx.ReadError, httpx.WriteError, httpx.CloseError))


def _run_sync(task):
    """Drive a synchronous operation without starting an asyncio event loop."""
    try:
        task.send(None)
    except StopIteration as done:
        return done.value
    finally:
        task.close()
    raise RuntimeError("synchronous template operation suspended")


class _DeadlineExceeded(TimeoutError):
    """The explicit call deadline expired before this request was submitted."""


class _Context:
    def __init__(self, cls, team_id, request_timeout, headers, asynchronous):
        self.cls = cls
        self.client = cls._client
        self.team = team_id
        self.timeout = request_timeout
        transport_timeout = _client_timeout(request_timeout)
        self.read_timeout = transport_timeout.read if isinstance(transport_timeout, httpx.Timeout) else transport_timeout
        self.deadline = time.monotonic() + request_timeout if request_timeout else None
        self.headers = headers
        self.asynchronous = asynchronous

    def options(self, *, template_id=None, body=UNSET, query=None):
        path = {"teamId": self.team}
        if template_id is not None:
            path["templateId"] = template_id
        return {"path": path, "query": {} if query is None else query, "body": body,
                "headers": self.headers, "request_timeout": self.timeout}

    def remaining(self, options):
        if self.deadline is None:
            return options
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise _DeadlineExceeded("the template operation reached its request_timeout")
        return {**options, "request_timeout": remaining}

    async def native(self, action, options):
        backend = native_template if action in native_template.ACTIONS else self.client._current_sandboxes
        read = action in ("GetTemplate", "ListTemplates")
        attempts = 3 if read and not active(self.client._connection_defaults).retries_explicit else 1
        deadline = self.deadline
        if attempts > 1 and self.timeout is None:
            transport = self.client._transport
            http = getattr(transport, "api_client", None)
            window = http._retry_window(self.asynchronous) if http and http._matches(transport._endpoint) else self.read_timeout
            deadline = time.monotonic() + window
        for attempt in range(attempts):
            try:
                options = self.remaining(options)
                if self.asynchronous:
                    return await backend.call_async(self.cls, action, options)
                return backend.call(self.cls, action, options)
            except (CloudApiError, httpx.TransportError) as exc:
                if attempt + 1 == attempts:
                    raise
                if not _transient_read_error(exc):
                    raise
                delay = float(attempt + 1)
                headers = getattr(exc, "headers", {})
                retry = next((v for k, v in headers.items() if k.lower() == "retry-after"), "")
                if retry.isdigit():
                    delay = max(delay, int(retry))
                elif retry:
                    try:
                        delay = max(delay, parsedate_to_datetime(retry).timestamp() - time.time())
                    except (ValueError, TypeError, OverflowError):
                        pass
                if deadline is not None:
                    remaining = deadline - time.monotonic() - delay
                    if remaining <= 0:
                        raise
                    options = {**options, "request_timeout": remaining}
                if self.asynchronous:
                    await asyncio.sleep(delay)
                else:
                    time.sleep(delay)

    async def write(self, action, template_id, body):
        options = self.options(template_id=template_id, body=body)
        return await self.native(action, options)


def handles(action, options):
    return action in native_template.ACTIONS or action == "CreateSandbox"


def call(cls, action, options, *, asynchronous):
    ctx = _Context(cls, options["path"].get("teamId", UNSET), options["request_timeout"], options["headers"], asynchronous)
    from ._native_profiles import dispatch
    task = dispatch(ctx, action, options)
    return task if asynchronous else _run_sync(task)
