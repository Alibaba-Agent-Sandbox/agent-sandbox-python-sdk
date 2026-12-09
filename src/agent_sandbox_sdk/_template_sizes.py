"""SDK sizing options. No size option is sent to the Sandbox create API."""

from __future__ import annotations

import json
import os
from decimal import Decimal
import re
import struct
from typing import NamedTuple

from ._common import UNSET


class Size(NamedTuple):
    cpu: int
    memory_size: int


BUILTIN_SIZES = (Size(2, 4096), Size(4, 8192), Size(8, 16384))
_PROFILES_ENV = "AGENT_SANDBOX_TEMPLATE_PROFILES"
_TEMPLATE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,35}")


def looks_managed(name):
    return isinstance(name, str) and re.fullmatch(r"abx_[A-Za-z0-9][A-Za-z0-9_-]*_[1-9][0-9]*_[1-9][0-9]*(?:_d)?", name) is not None


def _unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError(f"{_PROFILES_ENV} contains duplicate JSON keys")
    return result


def cpu_count(value):
    if type(value) not in (float, int):
        raise TypeError("cpu must be a whole number of vCPUs")
    if value < 1 or (type(value) is float and not value.is_integer()):
        raise ValueError("cpu must be a positive whole number of vCPUs")
    if value > (2**24 - 1) * 2**104:
        raise ValueError("cpu exceeds the template API's float32 range")
    if struct.unpack("!f", struct.pack("!f", value))[0] != value:
        raise ValueError("cpu must be representable in the template API without rounding")
    return int(value)


def memory_mb(value):
    if type(value) is not int:
        raise TypeError("memory_size must be an integer in MB")
    if not 1 <= value < 2**31:
        raise ValueError("memory_size must be between 1 and 2147483647 MB")
    return value


def profile_sizes(cpu, memory_size):
    """Default first; remaining distinct sizes have a language-independent order."""
    default = Size(cpu_count(cpu), memory_mb(memory_size))
    if default.cpu >= 2**63:
        raise ValueError("template CPU exceeds the signed 64-bit whole-number range")
    value = os.environ.get(_PROFILES_ENV)
    if not value:
        sizes = set(BUILTIN_SIZES)
    else:
        try:
            rows = json.loads(value, parse_float=Decimal, object_pairs_hook=_unique_object)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{_PROFILES_ENV} must contain valid JSON: {exc}") from exc
        if not isinstance(rows, list):
            raise ValueError(f"{_PROFILES_ENV} must contain a JSON array")
        sizes = set()
        for row in rows:
            if not isinstance(row, dict) or row.keys() != {"cpu", "memory_size"}:
                raise ValueError(f"each {_PROFILES_ENV} entry requires exactly cpu and memory_size")
            cpu = row["cpu"]
            if isinstance(cpu, Decimal):
                if not cpu.is_finite() or cpu < 1 or cpu > (2**24 - 1) * 2**104 or cpu != cpu.to_integral_value():
                    raise ValueError("cpu must be a positive whole number in the template API range")
                cpu = int(cpu)
            size = Size(cpu_count(cpu), memory_mb(row["memory_size"]))
            if size.cpu >= 2**63:
                raise ValueError("template CPU exceeds the signed 64-bit whole-number range")
            sizes.add(size)
    return (default, *sorted(sizes - {default}))


def physical_names(name, sizes):
    if not isinstance(name, str) or not _TEMPLATE_NAME.fullmatch(name):
        raise ValueError("name must start with a letter or digit and contain up to 36 ASCII letters, digits, '-' or '_'")
    names = tuple(f"abx_{name}_{s.cpu}_{s.memory_size}" + ("_d" if index == 0 else "")
                  for index, s in enumerate(sizes))
    if any(len(value) > 36 for value in names):
        raise ValueError("a generated template name exceeds 36 characters; shorten the template name")
    return names


def selected_size(sizes, requested):
    if requested is None:
        return sizes[0]
    if requested in sizes:
        return requested
    values = ", ".join(f"{s.cpu}/{s.memory_size}" for s in sizes)
    raise ValueError(f"no matching template profile for cpu={requested.cpu}, memory_size={requested.memory_size}. Available (vCPU/MB): {values}")


def check_fixed_size(template, requested):
    if template.template_type != "default":
        raise ValueError("only ordinary templates can start a sandbox")
    if requested is None:
        return
    runtime = template.runtime_config
    if runtime is UNSET or runtime.cpu is UNSET or runtime.memory_size is UNSET:
        raise ValueError("the template has no verified value for the requested size")
    if (runtime.cpu, runtime.memory_size) != requested:
        raise ValueError(f"no matching template profile. Available (vCPU/MB): {runtime.cpu}/{runtime.memory_size}")
