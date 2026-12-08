"""Cloud coordination for one account's regional Team. No process-local state is authoritative."""
from __future__ import annotations

import copy
from hashlib import sha256
import json
from typing import Callable, Protocol, TypeVar
from urllib.parse import urlsplit
from uuid import uuid4


class TemplateProfileStore(Protocol):
    """Atomic cloud store. A missing scope reads as (0, b"")."""

    def read(self, scope: str) -> tuple[int, bytes]: ...

    def compare_and_swap(self, scope: str, revision: int, value: bytes) -> bool: ...


class ProfileConflictError(ValueError):
    """The stored operation does not permit this change."""


T = TypeVar("T")
_FINAL = ("deleted", "cancelled")


def _scope(endpoint, team):
    url = urlsplit(endpoint if "://" in endpoint else f"https://{endpoint}")
    if not url.netloc or not team or "\n" in team or "\r" in team:
        raise ValueError("A regional endpoint and Team ID are required")
    host = url.hostname.lower()
    if ":" in host:
        host = f"[{host}]"
    if url.port is not None and (url.scheme, url.port) not in (("https", 443), ("http", 80)):
        host = f"{host}:{url.port}"
    return f"{url.scheme}://{host}\n{team}"


def _same_plan(a, b):
    def sizes(members):
        return [(m["cpu"], m["memory_size"], m["cloud_name"]) for m in members]
    return sizes(a) == sizes(b)


def _family(state, family_id, operation_id=None):
    family = state["families"].get(family_id)
    if family is None or (operation_id is not None and family["operation_id"] != operation_id):
        raise ProfileConflictError("This template operation has been replaced or is unavailable")
    return family


def _complete(family):
    if all(m["operation_state"] == "done" for m in family["members"]):
        family["state"] = {"create": "active", "update": "active", "delete": "deleted",
                           "cancel": "cancelled"}[family["operation"]]


class ProfileRegistry:
    def __init__(self, store: TemplateProfileStore, endpoint: str, team_id: str):
        self.store = store
        self.scope = _scope(endpoint, team_id)

    def _read(self):
        revision, raw = self.store.read(self.scope)
        if revision == 0 and not raw:
            return revision, {"schema": 1, "families": {}}
        if not raw or revision <= 0:
            raise ValueError("Invalid template registry row")
        state = json.loads(raw)
        if (not isinstance(state, dict) or state.get("schema") != 1 or
                not isinstance(state.get("families"), dict)):
            raise ValueError("Unsupported template registry format")
        for key, family in state["families"].items():
            if not isinstance(family, dict) or family.get("id") != key or not family.get("members"):
                raise ValueError("Invalid template profile record")
        return revision, state

    def _change(self, change: Callable[[dict], tuple[T, bool]]) -> T:
        for _ in range(16):
            revision, state = self._read()
            result, changed = change(state)
            if not changed:
                return result
            value = json.dumps(state, separators=(",", ":"), allow_nan=False).encode()
            if self.store.compare_and_swap(self.scope, revision, value):
                return result
        raise ProfileConflictError("Concurrent template changes prevented this operation; query its progress")

    def families(self):
        return list(self._read()[1]["families"].values())

    def lookup(self, template_id="", name="", operation_id="", client_token=""):
        if sum(bool(key) for key in (template_id, name, operation_id, client_token)) != 1:
            raise ValueError("Specify one template ID, name, operation ID, or client token")
        for f in self.families():
            if ((name and f["state"] not in _FINAL and f["name"] == name) or
                    (operation_id and operation_id == f["operation_id"]) or
                    (client_token and f["token"] == client_token and f["operation"] in ("create", "cancel")) or
                    (template_id and any(m["template_id"] == template_id for m in f["members"]))):
                return f
        return None

    def begin_create(self, name, token, request, members):
        operation_id = str(uuid4())
        token = token or operation_id
        plan = [{"cpu": m["cpu"], "memory_size": m["memory_size"], "cloud_name": m["cloud_name"],
                 "template_id": "", "operation_state": "pending"} for m in members]
        if not plan:
            raise ValueError("At least one template size is required")

        def begin(state):
            for f in state["families"].values():
                if f["token"] == token:
                    if (f["name"] != name or f["create_request"] != request or
                            not _same_plan(f["members"], plan)):
                        raise ProfileConflictError("The client token belongs to a different template request")
                    if f["operation"] != "create" or f["state"] in _FINAL:
                        raise ProfileConflictError("This create operation has already completed; query its ID")
                    return f, False
                if f["name"] == name and f["state"] not in _FINAL:
                    raise ProfileConflictError("This template name is already registered in the Team")
            family = {"id": operation_id, "name": name, "default_id": "", "state": "creating",
                      "operation_id": operation_id, "operation": "create", "token": token,
                      "request": request, "create_request": request, "members": copy.deepcopy(plan)}
            state["families"][operation_id] = family
            return family, True
        return self._change(begin)

    def begin_change(self, family_id, operation, request):
        if operation not in ("update", "delete", "cancel"):
            raise ValueError("Unknown template operation")
        next_id = str(uuid4())

        def begin(state):
            f = _family(state, family_id)
            if f["operation"] == operation and (f["state"] != "active" or operation != "update"):
                if f["request"] != request:
                    raise ProfileConflictError("Resume the existing operation with its original parameters")
                return f, False
            if operation == "cancel":
                if f["state"] != "creating" or any(m["operation_state"] in ("in_flight", "unknown")
                                                     for m in f["members"]):
                    raise ProfileConflictError("Creation is published or a physical write is unresolved")
            elif f["state"] != "active":
                raise ProfileConflictError("The current template operation must finish first")
            f.update(operation_id=next_id, operation=operation, request=request,
                     state={"update": "updating", "delete": "deleting", "cancel": "cancelling"}[operation])
            for member in f["members"]:
                member["operation_state"] = "done" if operation == "cancel" and not member["template_id"] else "pending"
                member.pop("error", None)
                member.pop("receipt", None)
            _complete(f)
            return f, True
        return self._change(begin)

    def claim(self, family_id, operation_id, index):
        def claim(state):
            f = _family(state, family_id, operation_id)
            m = f["members"][index]
            if m["operation_state"] == "done":
                return False, False
            if f["state"] in _FINAL or m["operation_state"] not in ("pending", "failed"):
                raise ProfileConflictError("The previous physical write is still unresolved")
            if f["operation"] in ("delete", "cancel") and index == 0 and any(
                    x["operation_state"] != "done" for x in f["members"][1:]):
                raise ProfileConflictError("The default template must be deleted last")
            if f["operation"] == "create" and index != 0 and not f["default_id"]:
                raise ProfileConflictError("The default template must be created first")
            m["operation_state"] = "in_flight"
            m.pop("error", None)
            return True, True
        return self._change(claim)

    def finish(self, family_id, operation_id, index, outcome, template_id="", error=None):
        if outcome not in ("done", "failed", "unknown"):
            raise ValueError("Invalid physical write outcome")

        def finish(state):
            f = _family(state, family_id, operation_id)
            m = f["members"][index]
            if m["operation_state"] != "in_flight":
                raise ProfileConflictError("No matching physical write is in flight")
            if template_id:
                if (m["template_id"] and m["template_id"] != template_id) or any(
                        other is not m and other["template_id"] == template_id
                        for family in state["families"].values() for other in family["members"]):
                    raise ProfileConflictError("This physical template ID belongs to another member")
                m["template_id"] = template_id
                if index == 0:
                    f["default_id"] = template_id
            if outcome == "done" and not m["template_id"]:
                raise ProfileConflictError("A physical template ID is needed for a successful receipt")
            m["operation_state"] = outcome
            if error and outcome == "done":
                m["receipt"] = {k: error[k] for k in ("http_status", "code", "message", "request_id")
                                if isinstance(error.get(k), str)}
            elif error:
                m["error"] = {k: error[k] for k in ("code", "request_id") if isinstance(error.get(k), str)}
            _complete(f)
            return f, True
        return self._change(finish)

    def check_launch(self, family_id, operation_id):
        # This read orders admission against a concurrent template update or delete.
        # An already submitted instance can complete using its original physical ID.
        f = _family(self._read()[1], family_id, operation_id)
        if f["state"] != "active":
            raise ProfileConflictError("The template is not available for a new Sandbox")

    def _source_key(self, sandbox_id):
        return self.scope + "\ninstance:" + sha256(sandbox_id.encode()).hexdigest()

    def record_instance(self, family_id, physical_id, sandbox_id):
        if not sandbox_id:
            return
        family = _family(self._read()[1], family_id)
        member = next((m for m in family["members"] if m["template_id"] == physical_id), None)
        if not physical_id or member is None:
            raise ProfileConflictError("The selected template does not match its recorded member")
        source = {"default_id": family["default_id"], "physical_id": physical_id,
                  "name": family["name"], "family_id": family_id, "physical_name": member["cloud_name"]}
        key = self._source_key(sandbox_id)
        value = json.dumps(source, separators=(",", ":")).encode()
        if not self.store.compare_and_swap(key, 0, value) and self.instance(sandbox_id) != source:
            raise ProfileConflictError("This Sandbox already has a different template source")

    @staticmethod
    def _source(row):
        revision, raw = row
        if revision == 0 and not raw:
            return None
        if revision != 1:
            raise ValueError("Invalid instance source revision")
        source = json.loads(raw)
        if not isinstance(source, dict) or not all(isinstance(source.get(k), str) and source[k]
                for k in ("default_id", "physical_id", "physical_name", "family_id", "name")):
            raise ValueError("Invalid instance source record")
        return source

    def instance(self, sandbox_id):
        return self._source(self.store.read(self._source_key(sandbox_id)))

    def instances(self, sandbox_ids):
        keys = {self._source_key(sid): sid for sid in sandbox_ids}
        read_many = getattr(self.store, "read_many", None)
        rows = read_many(list(keys)) if read_many is not None else {k: self.store.read(k) for k in keys}
        return {sid: source for k, sid in keys.items() if (source := self._source(rows[k])) is not None}
