"""SDK sizing options. No size option is sent to the Sandbox create API."""

from __future__ import annotations

import json
import os
from decimal import Decimal
from pathlib import Path
import re
import struct
from typing import NamedTuple

from ._common import UNSET


class Size(NamedTuple):
    cpu: int
    memory_size: int


BUILTIN_SIZES = (Size(2, 4096), Size(4, 8192), Size(8, 16384))
PROFILES_FILE = "AGENT_SANDBOX_TEMPLATE_PROFILES_FILE"
_TEMPLATE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,35}")


def looks_managed(name):
    return isinstance(name, str) and re.fullmatch(r"abx_[A-Za-z0-9][A-Za-z0-9_-]*_[1-9][0-9]*_[1-9][0-9]*(?:_d)?", name) is not None


def _unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError(f"{PROFILES_FILE} contains duplicate JSON keys")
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
    sizes = set(BUILTIN_SIZES)
    path = os.environ.get(PROFILES_FILE)
    if path:
        with Path(path).open(encoding="utf-8") as source:
            rows = json.load(source, parse_float=Decimal, object_pairs_hook=_unique_object)
        if not isinstance(rows, list):
            raise ValueError(f"{PROFILES_FILE} must contain a JSON array")
        for row in rows:
            if not isinstance(row, dict) or row.keys() != {"cpu", "memory_size"}:
                raise ValueError(f"each {PROFILES_FILE} entry requires exactly cpu and memory_size")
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


def selected_size(sizes, cpu=UNSET, memory_size=UNSET):
    if cpu is UNSET and memory_size is UNSET:
        return sizes[0]
    if cpu is not UNSET:
        cpu = cpu_count(cpu)
    if memory_size is not UNSET:
        memory_size = memory_mb(memory_size)
    matches = [s for s in sizes if (cpu is UNSET or cpu == s.cpu)
               and (memory_size is UNSET or memory_size == s.memory_size)]
    if len(matches) == 1:
        return matches[0]
    values = ", ".join(f"{s.cpu}/{s.memory_size}" for s in (matches or sizes))
    if matches:
        raise ValueError(f"multiple matching template profiles: {values} (vCPU/MB); supply both cpu and memory_size")
    raise ValueError(f"no matching template profile for cpu={cpu!r}, memory_size={memory_size!r}. Available (vCPU/MB): {values}")


def select_template(template, cpu, memory_size, *, launching=False):
    """Select only from records delivered by the verified cloud lookup."""
    profiles = getattr(template, "profiles", UNSET)
    if profiles is not UNSET:
        allowed = ("active",) if launching else ("active", "updating")
        if template.management.state not in allowed:
            raise ValueError(f"template is {template.management.state}")
        if launching:
            for item in profiles:
                if (item.operation_state != "done" or item.status is UNSET
                        or item.status.state != "ready"):
                    state = "unknown" if item.status is UNSET else item.status.state
                    raise ValueError(f"template {item.template_id} ({item.cpu} vCPU/{item.memory_size} MB) is {state}; "
                                     "all template profiles must be ready before starting a sandbox")
        choices = {Size(p.cpu, p.memory_size): p for p in profiles}
        profile = choices[selected_size(list(choices), cpu, memory_size)]
        if profile.template_id is UNSET:
            raise ValueError("the selected template size has no confirmed ID")
        return profile.template_id
    if template.template_type != "default":
        raise ValueError("only ordinary templates can start a sandbox")
    if cpu is UNSET and memory_size is UNSET:
        return template.template_id
    runtime = template.runtime_config
    if (runtime is UNSET or (cpu is not UNSET and runtime.cpu is UNSET)
            or (memory_size is not UNSET and runtime.memory_size is UNSET)):
        raise ValueError("the template has no verified value for the requested size")
    # With one provided component, an older template may omit the other in its response.
    if (cpu is not UNSET and runtime.cpu != cpu_count(cpu)) or (
            memory_size is not UNSET and runtime.memory_size != memory_mb(memory_size)):
        raise ValueError(f"no matching template profile. Available (vCPU/MB): {runtime.cpu}/{runtime.memory_size}")
    return template.template_id
