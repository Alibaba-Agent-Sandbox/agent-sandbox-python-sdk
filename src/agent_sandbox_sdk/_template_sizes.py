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
    cpu: int | float
    memory_size: int


BUILTIN_SIZES = (Size(2, 4096), Size(4, 8192), Size(8, 16384))
_PROFILES_ENV = "AGENT_SANDBOX_TEMPLATE_PROFILES"


def looks_managed(name):
    return isinstance(name, str) and re.fullmatch(r"(?s)abx_.+_[1-9][0-9]*_[1-9][0-9]*(?:_d)?", name) is not None


def _unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError(f"{_PROFILES_ENV} contains duplicate JSON keys")
    return result


def cpu_count(value):
    """Whole cores shared by the two SDKs' managed template names and tags."""
    if type(value) not in (float, int):
        raise TypeError("profile cpu must be a whole number of vCPUs")
    if not 1 <= value < 2**63 or int(value) != value or struct.unpack("!f", struct.pack("!f", value))[0] != value:
        raise ValueError("profile cpu must be a positive whole number representable without rounding")
    return int(value)


def memory_mb(value):
    if type(value) is not int:
        raise TypeError("memory_size must be an integer in MB")
    if not 1 <= value < 2**31:
        raise ValueError("memory_size must be between 1 and 2147483647 MB")
    return value


def profile_sizes(cpu, memory_size):
    """Default first; remaining distinct sizes have a language-independent order."""
    # A size outside the managed naming format is an ordinary POP request.
    try:
        default = Size(cpu_count(cpu), memory_mb(memory_size))
    except (TypeError, ValueError):
        return ()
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
                if not cpu.is_finite() or cpu < 1 or cpu >= 2**63 or cpu != cpu.to_integral_value():
                    raise ValueError("cpu must be a positive whole number in the managed profile format")
                cpu = int(cpu)
            size = Size(cpu_count(cpu), memory_mb(row["memory_size"]))
            sizes.add(size)
    return (default, *sorted(sizes - {default}))


def physical_names(name, sizes):
    if not name:
        raise ValueError("multi-size templates require a nonempty name")
    return tuple(f"abx_{name}_{s.cpu}_{s.memory_size}" + ("_d" if index == 0 else "")
                 for index, s in enumerate(sizes))


def selected_size(sizes, requested):
    if requested is None:
        return sizes[0]
    if requested in sizes:
        return requested
    values = ", ".join(f"{s.cpu}/{s.memory_size}" for s in sizes)
    raise ValueError(f"no matching template profile for cpu={requested.cpu}, memory_size={requested.memory_size}. Available (vCPU/MB): {values}")


def check_fixed_size(template, requested):
    if requested is None:
        return
    runtime = template.runtime_config
    if runtime is UNSET or runtime.cpu is UNSET or runtime.memory_size is UNSET:
        raise ValueError("the template has no verified value for the requested size")
    if (runtime.cpu, runtime.memory_size) != requested:
        raise ValueError(f"no matching template profile. Available (vCPU/MB): {runtime.cpu}/{runtime.memory_size}")
