"""Resolve explicit size options to an existing physical template before creation."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
import math
import re

from ._common import UNSET


_SET = "abx-profile-set"
_SIZES = "abx-profile-sizes"


def _label(size, separator="x"):
    cpu, memory = size
    cpu = str(int(cpu)) if cpu == int(cpu) else format(Decimal(str(cpu)), "f").replace(".", "p")
    return f"{cpu}{separator}{memory}"


def _runtime(item):
    runtime = item.runtime_config
    if runtime is UNSET or runtime.cpu is UNSET or runtime.memory_size is UNSET:
        return None
    return runtime.cpu, runtime.memory_size


@dataclass(frozen=True)
class _Family:
    key: str
    name: str
    sizes: tuple
    names: tuple[str, ...]


def _family(item):
    """Recognize only the cloud tags and naming format of existing SDK profiles."""
    if item.template_type != "default" or item.resource_tags is UNSET or _runtime(item) is None:
        return None
    tags = [(tag.tag_key, tag.tag_value) for tag in item.resource_tags if tag.tag_key in (_SET, _SIZES)]
    values = dict(tags)
    key, plan = values.get(_SET), values.get(_SIZES)
    if (len(tags) != 2 or not isinstance(key, str) or not re.fullmatch("[0-9a-f]{32}", key)
            or not isinstance(plan, str)):
        return None
    sizes = []
    for label in plan.split("."):
        if not re.fullmatch(r"-?[0-9]+(?:p[0-9]+)?x-?[0-9]+", label):
            return None
        cpu, memory = label.split("x")
        value = float(cpu.replace("p", "."))
        if not math.isfinite(value):
            return None
        size = (int(value) if value.is_integer() else value, int(memory))
        if _label(size) != label:
            return None
        sizes.append(size)
    if len(sizes) != len(set(sizes)) or sizes[1:] != sorted(sizes[1:]) or _runtime(item) not in sizes:
        return None
    index = sizes.index(_runtime(item))
    suffix = "_" + _label(sizes[index], "_") + ("_d" if index == 0 else "")
    if not item.name.startswith("abx_") or not item.name.endswith(suffix):
        return None
    name = item.name[4:-len(suffix)]
    if not name:
        return None
    names = tuple(f"abx_{name}_{_label(size, '_')}" + ("_d" if i == 0 else "")
                  for i, size in enumerate(sizes))
    return _Family(key, name, tuple(sizes), names)


def selection(arguments, options):
    """Yield read requests; return the unchanged request or its selected template ID."""
    cpu, memory = arguments.get("cpu", UNSET), arguments.get("memory_size", UNSET)
    if (cpu is UNSET) != (memory is UNSET):
        raise ValueError("cpu and memory_size must be supplied together")
    if cpu is UNSET:
        return options
    if type(cpu) not in (int, float) or (isinstance(cpu, float) and not math.isfinite(cpu)):
        raise TypeError("cpu must be a JSON number")
    if type(memory) is not int:
        raise TypeError("memory_size must be an integer in MB")
    body = options["body"]
    if body.keys() & {"snapshotId", "snapshotName"}:
        raise ValueError("snapshot sources do not select a template size; omit cpu and memory_size")
    requested = cpu, memory

    def identity(item):
        if item.team_id != arguments["team_id"] or not item.template_id:
            from ._control import CloudResponseContractError
            raise CloudResponseContractError("$.template", item.api_metadata)

    def read(action, *, template_id=None, query=None):
        path = {"teamId": arguments["team_id"]}
        if template_id is not None:
            path["templateId"] = template_id
        result = yield action, {**options, "path": path, "query": query or {}, "body": UNSET}
        if action == "GetTemplate":
            identity(result.template)
        return result

    # A nested generator drives all reads identically for sync and async callers.
    def complete(item):
        identity(item)
        if _runtime(item) is None:
            detail = (yield from read("GetTemplate", template_id=item.template_id)).template
            if detail.name != item.name or detail.template_id != item.template_id:
                from ._control import CloudResponseContractError
                raise CloudResponseContractError("$.template", detail.api_metadata)
            return detail
        return item

    if "templateId" in body:
        source = (yield from read("GetTemplate", template_id=body["templateId"])).template
    else:
        name = body["templateName"]
        found = {}
        query, seen = {}, set()
        while True:
            page = yield from read("ListTemplates", query=query)
            for item in page.templates:
                exact = item.name == name
                managed = (re.fullmatch(r"abx_" + re.escape(name) + r"_-?[0-9]+(?:p[0-9]+)?_-?[0-9]+_d", item.name)
                           and item.resource_tags is not UNSET and any(
                               tag.tag_key == _SET and isinstance(tag.tag_value, str)
                               and re.fullmatch("[0-9a-f]{32}", tag.tag_value) for tag in item.resource_tags))
                if not exact and not managed:
                    continue
                item = yield from complete(item)
                family = _family(item)
                if exact or (family is not None and family.name == name and item.name == family.names[0]):
                    found[item.template_id] = item
            token = page.next_token
            if token is UNSET or not token:
                break
            if token in seen:
                from ._control import CloudResponseContractError
                raise CloudResponseContractError("$.nextToken", page.api_metadata)
            seen.add(token)
            query = {"nextToken": token}
        if len(found) != 1:
            raise ValueError("template_name must match exactly one template in the specified Team")
        source = next(iter(found.values()))

    if _runtime(source) == requested:
        chosen = source
    else:
        family = _family(source)
        if family is None or requested not in family.sizes:
            raise ValueError("no matching template profile for cpu and memory_size")
        expected_name = family.names[family.sizes.index(requested)]
        query = {"resourceTags": [{"tagKey": _SET, "tagValue": family.key}]}
        found, seen = {}, set()
        while True:
            page = yield from read("ListTemplates", query=query)
            for item in page.templates:
                if item.name != expected_name:
                    continue
                item = yield from complete(item)
                if _family(item) == family and _runtime(item) == requested:
                    found[item.template_id] = item
            token = page.next_token
            if token is UNSET or not token:
                break
            if token in seen:
                from ._control import CloudResponseContractError
                raise CloudResponseContractError("$.nextToken", page.api_metadata)
            seen.add(token)
            query = {**query, "nextToken": token}
        if len(found) != 1:
            raise ValueError("no unique physical template matches cpu and memory_size")
        chosen = next(iter(found.values()))
    return {**options, "body": {**{key: value for key, value in body.items() if key != "templateName"},
                                  "templateId": chosen.template_id}}
