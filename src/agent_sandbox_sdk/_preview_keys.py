"""Resolve a current-service API key for one Team using its POP client."""

from __future__ import annotations

import re
from copy import copy
from contextlib import contextmanager
from datetime import datetime, timezone
from threading import Lock

from ._common import UNSET
from ._transport import _release_unsent_key


_EXPIRY = re.compile(
    r"(\d{4}-\d{2}-\d{2})[Tt](\d{2}:\d{2}:\d{2})(?:\.(\d+))?"
    r"([Zz]|[+-](?:[01]\d|2[0-3]):[0-5]\d)", re.ASCII,
)


class PreviewTeamKeyError(ValueError):
    """Team key selection or readable key material is insufficient."""


def _usable(key, team_id: str) -> bool:
    if key is None or key is UNSET or key.team_id != team_id:
        raise PreviewTeamKeyError("POP did not confirm the requested Team for this API key")
    if not isinstance(key.api_key_id, str) or not key.api_key_id:
        raise PreviewTeamKeyError("POP did not return a Team API key ID")
    if key.status not in ("active", "inactive"):
        raise PreviewTeamKeyError("POP did not confirm whether the Team API key is active")
    if key.status == "inactive":
        return False
    if key.expire_time is UNSET or key.expire_time == "":
        return True
    try:
        match = _EXPIRY.fullmatch(key.expire_time) if isinstance(key.expire_time, str) else None
        if match is None:
            raise ValueError
        date, clock, fraction, offset = match.groups()
        # Python 3.10 only accepts exactly 3 or 6 fractional digits.
        subseconds = ("." + fraction[:6].ljust(6, "0")) if fraction else ""
        zone = "+00:00" if offset.upper() == "Z" else offset
        expiry = datetime.fromisoformat(f"{date}T{clock}{subseconds}{zone}")
    except ValueError:
        raise PreviewTeamKeyError("POP returned an invalid Team API key expiry") from None
    return expiry > datetime.now(timezone.utc)


class _Candidates:
    """Confirm every page of the Team-filtered search before deciding that no key exists."""

    def __init__(self, team_id: str):
        self.team_id = team_id
        self.ids = set()
        self.selected = None
        self.page_number = 0
        self.total = None

    def add(self, items, result):
        self.page_number += 1
        envelope = result.api_metadata.envelope_fields
        number, total = envelope.get("pageNumber"), envelope.get("total")
        if (type(number) is not int or number != self.page_number or type(total) is not int
                or self.total is not None and self.total != total or len(self.ids) + len(items) > total):
            raise PreviewTeamKeyError("The Team API key list changed or skipped a page; repeat the lookup")
        self.total = total
        for key in items:
            usable = _usable(key, self.team_id)
            if key.api_key_id in self.ids:
                raise PreviewTeamKeyError("POP returned a repeated Team API key ID; repeat the lookup")
            self.ids.add(key.api_key_id)
            if usable:
                if self.selected is not None:
                    raise PreviewTeamKeyError("Multiple active Team API keys are available; pass api_key explicitly")
                self.selected = key.api_key_id

    def result(self):
        if len(self.ids) != self.total:
            raise PreviewTeamKeyError("POP did not return the complete Team API key list")
        return self.selected


def _plaintext(value, mask) -> bool:
    return (isinstance(value, str) and value.startswith("e2b_") and len(value) > 4
            and value.isascii() and value.isprintable() and " " not in value
            and "*" not in value and value != mask)


class PreviewTeamKeys:
    def __init__(self, client, *, create_if_missing: bool = False):
        if not isinstance(create_if_missing, bool):
            raise TypeError("create_if_missing must be bool")
        self._client = client
        self._create_if_missing = create_if_missing
        self._read_only = False
        self._creation_attempts = set()
        self._created_keys = {}
        self._lock = Lock()

    def for_client(self, client, *, read_only=False):
        scoped = copy(self)
        scoped._client = client
        if read_only:
            scoped._create_if_missing = False
            scoped._read_only = True
        return scoped

    def _created_id(self, team_id):
        with self._lock:
            created = self._created_keys.get(team_id)
            return None if created is None else created[0]

    def _value(self, response, team_id, expected_id=None):
        key = response.api_key
        if not _usable(key, team_id) or expected_id is not None and key.api_key_id != expected_id:
            raise PreviewTeamKeyError("POP did not confirm the selected Team API key identity and validity")
        value = key.api_key_value
        with self._lock:
            created = self._created_keys.get(team_id)
            if created is not None and key.api_key_id != created[0]:
                raise PreviewTeamKeyError("The API key created by this client changed; pass api_key explicitly")
            if _plaintext(value, key.api_key_mask):
                if created is not None and value != created[1]:
                    raise PreviewTeamKeyError("The API key created by this client was rotated; pass api_key explicitly")
                if expected_id is None:
                    # POP only promises plaintext at creation. Keep our own key
                    # in this client so the same program can subsequently clean up.
                    self._created_keys[team_id] = (key.api_key_id, value)
                return value
        if created is not None and expected_id is not None:
            # Some services return a masked value as well as (or instead of)
            # apiKeyMask. Reject a visible rotation before using our credential.
            saved = created[1]
            mask = saved[:8] + "****" + saved[-4:]
            if (key.api_key_mask in (UNSET, "", mask) and value in (UNSET, "", mask)):
                return saved
        raise PreviewTeamKeyError("POP did not return a usable plaintext API key; pass api_key explicitly")

    @contextmanager
    def _claim_creation(self, team_id):
        if self._read_only:
            raise PreviewTeamKeyError("No active Team API key is available for metrics; supply an existing api_key")
        if not self._create_if_missing:
            raise PreviewTeamKeyError("No active Team API key is available; pass api_key or explicitly enable key creation")
        # No I/O under the lock. An uncertain response must not cause a second
        # create from another thread, event loop or subsequent call on this client.
        with self._lock:
            if team_id in self._creation_attempts:
                raise PreviewTeamKeyError("API key creation was already requested; check the Team key list before retrying")
            self._creation_attempts.add(team_id)

        def release():
            with self._lock:
                self._creation_attempts.remove(team_id)

        token = _release_unsent_key.set(release)
        try:
            yield
        finally:
            _release_unsent_key.reset(token)

    def get(self, team_id: str, *, request_timeout=None) -> str:
        if not isinstance(team_id, str) or not team_id.strip():
            raise ValueError("team_id is required to resolve a preview API key")
        keys = self._client.ApiKey
        selected = self._created_id(team_id)
        if selected is None:
            pages = keys.list(team_id=team_id, status="active", max_results=100,
                              request_timeout=request_timeout)
            candidates = _Candidates(team_id)
            while pages.has_next:
                items = pages.next_items()
                candidates.add(items, pages.last_result)
            selected = candidates.result()
        if selected is not None:
            response = keys.get_info(selected, team_id=team_id, request_timeout=request_timeout)
            return self._value(response, team_id, selected)
        with self._claim_creation(team_id):
            response = keys.create(team_id=team_id, name="agent-sandbox-sdk-preview",
                                   request_timeout=request_timeout)
        return self._value(response, team_id)

    async def get_async(self, team_id: str, *, request_timeout=None) -> str:
        if not isinstance(team_id, str) or not team_id.strip():
            raise ValueError("team_id is required to resolve a preview API key")
        keys = self._client.AsyncApiKey
        selected = self._created_id(team_id)
        if selected is None:
            pages = keys.list(team_id=team_id, status="active", max_results=100,
                              request_timeout=request_timeout)
            candidates = _Candidates(team_id)
            while pages.has_next:
                items = await pages.next_items()
                candidates.add(items, pages.last_result)
            selected = candidates.result()
        if selected is not None:
            response = await keys.get_info(selected, team_id=team_id, request_timeout=request_timeout)
            return self._value(response, team_id, selected)
        with self._claim_creation(team_id):
            response = await keys.create(team_id=team_id, name="agent-sandbox-sdk-preview",
                                         request_timeout=request_timeout)
        return self._value(response, team_id)
