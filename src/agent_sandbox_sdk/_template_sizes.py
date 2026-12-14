"""SDK sizing options. No size option is sent to the Sandbox create API."""

from __future__ import annotations

import json
import math
import os
from decimal import Decimal
import re
import struct
from typing import NamedTuple

from ._common import UNSET


class Size(NamedTuple):
    cpu: int | float
    memory_size: int

    def label(self, separator="x"):
        # A dot separates sizes in the cloud tag, so encode the decimal point as p.
        cpu = str(int(self.cpu)) if self.cpu == int(self.cpu) else format(Decimal(str(self.cpu)), "f").replace(".", "p")
        return f"{cpu}{separator}{self.memory_size}"


BUILTIN_SIZES = (Size(2, 4096), Size(4, 8192), Size(8, 16384))
_PROFILES_ENV = "AGENT_SANDBOX_TEMPLATE_PROFILES"


def looks_managed(name):
    return isinstance(name, str) and re.fullmatch(r"(?s)abx_.+_-?[0-9]+(?:p[0-9]+)?_-?[0-9]+(?:_d)?", name) is not None


def _unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError(f"{_PROFILES_ENV} contains duplicate JSON keys")
    return result


def _profile_cpu(value):
    if type(value) not in (int, Decimal, float):
        raise TypeError("profile cpu must be a JSON number")
    cpu = float(Decimal(value))
    if not math.isfinite(cpu):
        raise ValueError("profile cpu must be finite")
    if cpu.is_integer():
        cpu = int(cpu)
    if Decimal(str(cpu)) != value:
        raise ValueError("profile cpu cannot round-trip without changing the requested size")
    return cpu


def memory_mb(value):
    if type(value) is not int:
        raise TypeError("memory_size must be an integer in MB")
    if not -(2**31) <= value < 2**31:
        raise ValueError("memory_size must fit an int32")
    return value


def parse_size(label):
    cpu, memory = label.split("x")
    value = float(cpu.replace("p", "."))
    if not math.isfinite(value):
        raise ValueError("invalid profile cpu")
    size = Size(int(value) if value.is_integer() else value, memory_mb(int(memory)))
    if size.label() != label:
        raise ValueError("invalid profile size")
    return size


def profile_sizes(cpu, memory_size):
    """Default first; remaining distinct sizes have a language-independent order."""
    # A size outside the managed naming format is an ordinary POP request.
    if (type(cpu) not in (int, float) or not 1 <= cpu < 2**63 or int(cpu) != cpu
            or struct.unpack("!f", struct.pack("!f", cpu))[0] != cpu
            or type(memory_size) is not int or not 1 <= memory_size < 2**31):
        return ()
    default = Size(int(cpu), memory_size)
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
            size = Size(_profile_cpu(row["cpu"]), memory_mb(row["memory_size"]))
            sizes.add(size)
    return (default, *sorted(sizes - {default}))


def physical_names(name, sizes):
    if not name:
        raise ValueError("multi-size templates require a nonempty name")
    return tuple(f"abx_{name}_{s.label('_')}" + ("_d" if index == 0 else "")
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
