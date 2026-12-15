"""Submit and wait for a regional template build using the current Team gateway."""
from __future__ import annotations

import asyncio
from contextlib import suppress
from dataclasses import replace
from datetime import datetime
import hashlib
import os
import stat
import tarfile
import time
from typing import Callable, get_args

import httpx
from dateutil.parser import isoparse
from e2b.api import client_async, client_sync, proxy_to_config
from e2b.io_utils import aiter_io_chunks, iter_io_chunks
from e2b.template.consts import FILE_UPLOAD_TIMEOUT_SECONDS, GZIP, RESOLVE_SYMLINKS
from e2b.template.main import TemplateBuilder as E2BRecipe, TemplateFinal as E2BFinal
from e2b.template.types import InstructionType
from e2b.template.logger import LogEntry, LogEntryEnd, LogEntryLevel, LogEntryStart, default_build_logger as _logger
from e2b.template.utils import read_dockerignore, tar_file_stream

from ._control import CloudApiError, CloudResponseContractError, _metadata, _service_error
from ._connection_options import active
from ._profile_operations import _run_sync
from ._proxy import DIRECT_CONNECTION
from ._recipe import FinalTemplateRecipe
from ._transport import _result
from ._team_key_resources import _catalog, _catalog_async


def default_build_logger(min_level: LogEntryLevel | None = None) -> Callable[[LogEntry], None]:
    """Display unknown service levels as info while preserving their label."""
    display = _logger(min_level)

    def log(entry: LogEntry) -> None:
        if entry.level not in get_args(LogEntryLevel):
            entry = replace(entry, level="info", message=f"[{entry.level}] {entry.message}")
        display(entry)

    return log


def execute(cls, arguments, *, wait, asynchronous):
    task = _build(cls, wait=wait, asynchronous=asynchronous,
                  **{key: value for key, value in arguments.items() if key != "cls"})
    return task if asynchronous else _run_sync(task)


def _reservation(name, tags, cpu_count, memory_mb, min_free_disk_mb):
    if tags is not None and (not isinstance(tags, list) or any(not isinstance(tag, str) for tag in tags)):
        raise TypeError("tags must be a list of strings")
    sizes = {"cpuCount": cpu_count, "memoryMB": memory_mb, "minFreeDiskMb": min_free_disk_mb}
    if cpu_count is not None and type(cpu_count) not in (int, float):
        raise TypeError("cpu_count must be a number")
    if any(value is not None and type(value) is not int for value in (memory_mb, min_free_disk_mb)):
        raise TypeError("memory_mb and min_free_disk_mb must be integers")
    body = {key: value for key, value in sizes.items() if value is not None}
    if name is not None:
        body["name"] = name
    if tags is not None:
        body["tags"] = tags
    return body


def _verify_archive(archive, context, step):
    """Check E2B's COPY identity against the actual upload, without reopening source files."""
    src, dest = step["args"][:2]
    digest = hashlib.sha256(f"COPY {src} {dest}".encode())
    with tarfile.open(fileobj=archive) as tar:
        for member in tar:
            relative = os.path.normpath(member.name)
            if member.islnk():
                member = tar.getmember(member.linkname)
            if member.isfile():
                digest.update(f"{relative}{stat.S_IFREG | member.mode}{member.size}".encode())
                with tar.extractfile(member) as file:
                    for chunk in iter_io_chunks(file):
                        digest.update(chunk)
            else:
                # E2B includes directory and link sizes, which tar stores as zero.
                info = os.stat(os.path.join(context, relative), follow_symlinks=not member.issym())
                digest.update(f"{relative}{stat.S_IFMT(info.st_mode) | member.mode}{info.st_size}".encode())
                if member.issym():
                    digest.update(member.linkname.encode())
    if digest.hexdigest() != step["filesHash"]:
        raise CloudApiError(message="COPY files changed after the build cache check")
    archive.seek(0)


async def _upload_context(call, template_id, recipe, instructions, settings, timeout, log, asynchronous):
    context = recipe._file_context_path
    for step in instructions:
        if step["type"] != InstructionType.COPY:
            continue
        path = step["args"][0]
        link = await call("GetTemplateUploadLink", templateID=template_id, hash=step["filesHash"])
        url = link.get("url")
        if not url or (link["present"] and not step.get("forceUpload")):
            log(f"Skipping upload of '{path}', already cached")
            continue
        scheme = httpx.URL(url)
        if scheme.scheme not in ("http", "https") or not scheme.host or scheme.userinfo:
            raise ValueError("template file upload requires an HTTP(S) URL")
        # The signed URL gets only the upload headers, never Team credentials or cookies.
        headers = httpx.Headers(link.get("headers"))
        proxy = DIRECT_CONNECTION if settings.proxy == "" else proxy_to_config(settings.proxy)
        options = dict(timeout=FILE_UPLOAD_TIMEOUT_SECONDS if timeout is None else timeout, follow_redirects=False)
        patterns = [*recipe._file_ignore_patterns, *read_dockerignore(context)]
        symlinks, gzip = step.get("resolveSymlinks"), step.get("gzip")
        try:
            with tar_file_stream(path, context, patterns, RESOLVE_SYMLINKS if symlinks is None else symlinks,
                                 GZIP if gzip is None else gzip) as archive:
                _verify_archive(archive, context, step)
                headers["Content-Length"] = str(os.fstat(archive.fileno()).st_size)
                if asynchronous:
                    async with httpx.AsyncClient(transport=client_async.get_httpx_transport(proxy), **options) as client:
                        response = await client.put(url, content=aiter_io_chunks(archive), headers=headers)
                else:
                    with httpx.Client(transport=client_sync.get_httpx_transport(proxy), **options) as client:
                        response = client.put(url, content=archive, headers=headers)
        except (OSError, httpx.HTTPError, tarfile.TarError) as error:
            raise CloudApiError(message="Template file upload failed", cause=error) from None
        if not response.is_success:
            status, response_headers, body = _result(response)
            raise _service_error(status, response_headers, body if isinstance(body, dict) else {},
                                 _metadata(status, response_headers, body))
        log(f"Uploaded '{path}'")


async def _wait_for_build(call, result, on_log, asynchronous):
    offset = 0
    terminal = None
    while True:
        status = await call("GetTemplateBuildStatus", {"logsOffset": offset},
                            templateID=result.template_id, buildID=result.build_id)
        if (status.template_id, status.build_id) != (result.template_id, result.build_id):
            raise CloudResponseContractError("$.templateID/buildID", status.api_metadata)
        if on_log:
            for entry in status.log_entries:
                try:
                    log = LogEntry(timestamp=isoparse(entry["timestamp"]), level=entry["level"], message=entry["message"])
                except (KeyError, TypeError, ValueError):
                    raise CloudResponseContractError("$.logEntries", status.api_metadata) from None
                on_log(log)
        offset += len(status.log_entries)
        if terminal is None and status.status in ("ready", "error"):
            terminal = status
        if terminal is not None:
            if status.log_entries:
                continue
            if terminal.status == "ready":
                return
            reason = terminal.reason if isinstance(terminal.reason, dict) else {}
            raise CloudApiError(status_code=terminal.api_metadata.status_code, code=terminal.status,
                                message=reason.get("message", "Build failed"), details=reason,
                                request_id=terminal.api_metadata.request_id, headers=terminal.api_metadata.headers)
        if asynchronous:
            await asyncio.sleep(0.2)
        else:
            time.sleep(0.2)


async def _build(cls, *, template, name, alias, tags, cpu_count, memory_mb, min_free_disk_mb, skip_cache,
                 on_build_logs, team_id, request_timeout, api_headers, wait, asynchronous):
    if name is None or name == "":
        name = alias if alias is not None else name
    if name is not None and not isinstance(name, str):
        raise TypeError("template name must be a string")
    if isinstance(template, FinalTemplateRecipe):
        template = template._for_export()
    if not isinstance(template, (E2BRecipe, E2BFinal)):
        raise TypeError("template must be an SDK or E2B template recipe")
    if type(skip_cache) is not bool:
        raise TypeError("skip_cache must be a bool")
    if on_build_logs is not None and not callable(on_build_logs):
        raise TypeError("on_build_logs must be callable")
    reservation = _reservation(name, tags, cpu_count, memory_mb, min_free_disk_mb)
    recipe = template._template
    settings = active(cls._client._connection_defaults)

    async def call(action, query=None, **kwargs):
        args = (cls, action, team_id, request_timeout, api_headers, query or {})
        if asynchronous:
            return await _catalog_async(*args, **kwargs)
        return _catalog(*args, **kwargs)

    def log(message):
        if on_build_logs:
            on_build_logs(LogEntry(timestamp=datetime.now(), level="info", message=message))

    def finish():
        if wait and on_build_logs:
            on_build_logs(LogEntryEnd(timestamp=datetime.now(), message="Build finished"))

    if wait and on_build_logs:
        on_build_logs(LogEntryStart(timestamp=datetime.now(), message="Build started"))
    reserved = None
    completed = False
    try:
        instructions = recipe._instructions_with_hashes()
        tag_list = f" with tags: {', '.join(tags)}" if tags else ""
        log(f"Requesting build for template: {name or ''}{tag_list}")
        reserved = await call("RequestTemplateBuild", body=reservation)
        log(f"Template created with ID: {reserved.template_id}, Build ID: {reserved.build_id}")
        timeout = request_timeout if request_timeout is not None else settings.request_timeout
        await _upload_context(call, reserved.template_id, recipe, instructions, settings, timeout, log, asynchronous)
        log("All file uploads completed")
        trigger_body = recipe._serialize(instructions)
        if skip_cache:
            trigger_body["force"] = True
        log("Starting building...")
        triggered = await call("TriggerTemplateBuild", templateID=reserved.template_id, buildID=reserved.build_id, body=trigger_body)
        result = replace(reserved, api_metadata=triggered)
        if name is not None:
            result = replace(result, name=name, alias=name)
        if wait:
            log("Waiting for logs...")
            await _wait_for_build(call, result, on_build_logs, asynchronous)
        completed = True
        finish()
        return result
    except BaseException as error:
        if not completed:
            # An end notification must not replace a prior service error or cancellation.
            with suppress(Exception):
                finish()
        if reserved is not None:
            error.template_id, error.build_id = reserved.template_id, reserved.build_id
            error.request_metadata = reserved.request_metadata
        raise
