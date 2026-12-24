"""Read instance samples directly from the regional Team-key service."""
from contextlib import nullcontext
from dataclasses import dataclass
from datetime import datetime
import re

import httpx

from ._common import UNSET
from ._control import CloudApiError, CloudResponseContractError, _metadata
from ._connection_options import ConnectionOptions, http_options, log_response, send_control, send_control_async
from ._proxy import mark_forward_proxy_headers
from ._transport import _path_segment, _result
from .api_client import ConnectionConfig


@dataclass
class SandboxMetrics:
    """One platform sample. Memory and disk values are in bytes."""

    cpu_count: int
    cpu_used_pct: float
    disk_total: int
    disk_used: int
    mem_total: int
    mem_used: int
    mem_cache: int
    timestamp: datetime


def _timestamp(value):
    # Normalize subsecond precision and the UTC suffix for Python 3.10.
    text = re.sub(r"\.(\d+)", lambda match: "." + match[1][:6].ljust(6, "0"), value)
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def _samples(sandbox_id, response):
    status, headers, payload = response
    meta = _metadata(status, headers, payload)
    if not 200 <= status < 300:
        body = payload if isinstance(payload, dict) else {}
        code = body.get("code", body.get("Code", UNSET))
        error = CloudApiError(
            status_code=status, code=str(code) if type(code) in (int, float) else code,
            message=body.get("message", body.get("Message", httpx.codes.get_reason_phrase(status))),
            request_id=meta.request_id, headers=headers, details=body.get("details", body.get("Details", UNSET)),
            access_denied_detail=body.get("accessDeniedDetail", body.get("AccessDeniedDetail", UNSET)),
        )
        error.raw_code = code
        if status == 404:
            error.args = (f"Sandbox {sandbox_id} not found",)
        raise error
    if status == 204:
        return []
    if not isinstance(payload, list):
        raise CloudResponseContractError("$", meta)
    samples = []
    for index, item in enumerate(payload):
        try:
            if "timestampUnix" not in item:
                raise KeyError("timestampUnix")
            samples.append(SandboxMetrics(
                cpu_count=item["cpuCount"], cpu_used_pct=item["cpuUsedPct"],
                disk_total=item["diskTotal"], disk_used=item["diskUsed"],
                mem_total=item["memTotal"], mem_used=item["memUsed"], mem_cache=item["memCache"],
                timestamp=_timestamp(item["timestamp"]),
            ))
        except KeyError as exc:
            raise CloudResponseContractError(f"$[{index}].{exc.args[0]}", meta) from None
        except (TypeError, ValueError):
            raise CloudResponseContractError(f"$[{index}]", meta) from None
    return samples


class _MetricsRequest:
    """Reuse a matching control pool without inheriting its authentication."""

    def __init__(self, owner, sandbox_id, start, end, params, *, asynchronous):
        opts = params.copy()
        debug = opts.pop("_sdk_debug", False)
        config = ConnectionConfig(**opts)
        self.url = httpx.URL(config.api_url + "/sandboxes/" + _path_segment(sandbox_id) + "/metrics",
                             params={k: int(v.timestamp()) for k, v in (("start", start), ("end", end)) if v is not None})
        self.headers = {**config.headers, "X-API-Key": config.api_key}
        self.settings = ConnectionOptions(proxy=config.proxy, logger=config.logger, debug=debug, retries=config.retries)
        self.scope = owner._transport.api_client
        if self.scope is not None and not self.scope._matches(self.url):
            self.scope = None
        self.raw = self.scope._get(asynchronous) if self.scope is not None else None
        self.timeout = params.get("request_timeout")
        limits = (self.raw.timeout if self.raw is not None and self.timeout is None
                  else httpx.Timeout(config.request_timeout))
        self.limits = limits.as_dict()
        self.retry_window = min((v for v in self.limits.values() if v is not None), default=60.0)
        self.borrow = self.raw is not None and config.proxy is None
        self.transport_options = http_options(ConnectionOptions(proxy=config.proxy))

    def request(self, limit):
        request = httpx.Request("GET", self.url, headers=self.headers)
        if self.scope is not None:
            self.scope._decorate(request, self.raw, limit)
        else:
            request.extensions["timeout"] = self.limits.copy() if limit is None else httpx.Timeout(limit or None).as_dict()
        # The request can contain headers also configured on a forward proxy.
        # Mark only proxy-exclusive headers as hop-by-hop.
        mark_forward_proxy_headers(self.settings.proxy, self.url, request.headers)
        return request

    def response(self, response):
        if self.raw is not None and not self.borrow:
            self.raw.cookies.extract_cookies(response)
        log_response(self.settings, response)
        return _result(response)


def read_metrics(owner, sandbox_id, start, end, params):
    call = _MetricsRequest(owner, sandbox_id, start, end, params, asynchronous=False)
    pool = nullcontext(call.raw) if call.borrow else httpx.Client(**call.transport_options)
    with pool as client:
        def send(limit):
            return call.response(client.send(call.request(limit), auth=None, follow_redirects=False))

        result = send_control("GetMetrics", call.timeout, send, method="GET", settings=call.settings,
                              retry_window=call.retry_window)
    return _samples(sandbox_id, result)


async def read_metrics_async(owner, sandbox_id, start, end, params):
    call = _MetricsRequest(owner, sandbox_id, start, end, params, asynchronous=True)
    pool = nullcontext(call.raw) if call.borrow else httpx.AsyncClient(**call.transport_options)
    async with pool as client:
        async def send(limit):
            return call.response(await client.send(call.request(limit), auth=None, follow_redirects=False))

        result = await send_control_async("GetMetrics", call.timeout, send, method="GET", settings=call.settings,
                                          retry_window=call.retry_window)
    return _samples(sandbox_id, result)
