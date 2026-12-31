"""Resolve a current-service API key for one Team using its POP client."""

from __future__ import annotations

import re
from datetime import datetime, timezone

import httpx

from ._common import UNSET
from ._control import CloudApiError, CloudResponseContractError, native_payload


_EXPIRY = re.compile(
    r"(\d{4}-\d{2}-\d{2})[Tt](\d{2}:\d{2}:\d{2})(?:\.(\d+))?"
    r"([Zz]|[+-](?:[01]\d|2[0-3]):[0-5]\d)", re.ASCII,
)


class PreviewTeamKeyError(ValueError):
    """Team key selection or readable key material is insufficient."""


def _usable(key, team_id: str) -> bool:
    if key.get("teamID") != team_id:
        raise PreviewTeamKeyError("POP did not confirm the requested Team for this API key")
    if not isinstance(key.get("apiKeyID"), str) or not key.get("apiKeyID"):
        raise PreviewTeamKeyError("POP did not return a Team API key ID")
    status = key.get("status")
    if not isinstance(status, str) or not status:
        raise PreviewTeamKeyError("POP did not confirm whether the Team API key is active")
    if status != "active":
        return False
    if "expireTime" not in key or key["expireTime"] == "":
        return True
    try:
        match = _EXPIRY.fullmatch(key["expireTime"]) if isinstance(key["expireTime"], str) else None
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
        self.selected = []
        self.page_number = 0
        self.total = None

    def add(self, page):
        self.page_number += 1
        items = page["apiKeys"]
        number, total = page["pageNumber"], page["total"]
        if (number != self.page_number
                or self.total is not None and self.total != total or len(self.ids) + len(items) > total):
            raise PreviewTeamKeyError("The Team API key list changed or skipped a page; repeat the lookup")
        self.total = total
        for key in items:
            usable = _usable(key, self.team_id)
            if key["apiKeyID"] in self.ids:
                raise PreviewTeamKeyError("POP returned a repeated Team API key ID; repeat the lookup")
            self.ids.add(key["apiKeyID"])
            if usable:
                self.selected.append(key["apiKeyID"])
        return number * page["pageSize"] < total

    def result(self):
        if len(self.ids) != self.total:
            raise PreviewTeamKeyError("POP did not return the complete Team API key list")
        if not self.selected:
            raise PreviewTeamKeyError("No active Team API key is available; supply an existing api_key for this Team")
        return self.selected


def _plaintext(value, mask) -> bool:
    return (isinstance(value, str) and bool(value)
            and value.isascii() and value.isprintable() and " " not in value
            and "*" not in value and value != mask)


def _checked_read(action, response, team_id=None, key_id=None):
    metadata, payload = native_payload(action, response)
    if action == "GetTeam":
        team = payload.get("team")
        if not team or team.get("teamID") != team_id:
            raise CloudResponseContractError("$.team.teamID", metadata)
        return team
    if action == "DescribeApiKey":
        key = payload.get("apiKey")
        if not key or key.get("teamID") != team_id:
            raise CloudResponseContractError("$.apiKey.teamID", metadata)
        if key.get("apiKeyID") != key_id:
            raise CloudResponseContractError("$.apiKey.apiKeyID", metadata)
        return key

    for field, minimum in (("pageNumber", 1), ("pageSize", 1), ("total", 0)):
        if type(payload.get(field)) is not int or payload[field] < minimum:
            raise CloudResponseContractError(f"$.{field}", metadata)
    items = "teams" if action == "ListTeams" else "apiKeys"
    if not isinstance(payload.get(items), list):
        raise CloudResponseContractError(f"$.{items}", metadata)
    if action == "ListApiKeys" and any(k.get("teamID") != team_id for k in payload[items]):
        raise CloudResponseContractError("$.apiKey.teamID", metadata)
    return payload


class PreviewTeamKeys:
    """Private RAM-signed reads. An explicit Team ID needs no Team listing permission."""

    def __init__(self, client):
        self._client = client

    def _options(self, *, path=None, query=None, request_timeout=None):
        timeout, headers = self._client._options(request_timeout, None)
        return dict(path=path or {}, query=query or {}, body=UNSET, headers=headers, request_timeout=timeout)

    def _read(self, action, **kwargs):
        try:
            return self._client._transport.request(action, **self._options(**kwargs))
        except httpx.TransportError as error:
            raise CloudApiError(message="Cloud request transport failed", cause=error) from None

    async def _read_async(self, action, **kwargs):
        try:
            return await self._client._transport.request_async(action, **self._options(**kwargs))
        except httpx.TransportError as error:
            raise CloudApiError(message="Cloud request transport failed", cause=error) from None

    def list_teams(self, *, page_number=1):
        response = self._read("ListTeams", query={"pageNumber": page_number, "pageSize": 100})
        return _checked_read("ListTeams", response)

    async def list_teams_async(self, *, page_number=1):
        response = await self._read_async("ListTeams", query={"pageNumber": page_number, "pageSize": 100})
        return _checked_read("ListTeams", response)

    def team(self, team_id):
        response = self._read("GetTeam", path={"teamID": team_id})
        return _checked_read("GetTeam", response, team_id)

    async def team_async(self, team_id):
        response = await self._read_async("GetTeam", path={"teamID": team_id})
        return _checked_read("GetTeam", response, team_id)

    @staticmethod
    def _query(team_id, page_number):
        if not isinstance(team_id, str) or not team_id.strip():
            raise ValueError("team_id is required to resolve a preview API key")
        return {"teamID": team_id, "status": "active", "pageNumber": page_number, "pageSize": 100}

    def list_keys(self, team_id, *, page_number=1, request_timeout=None):
        response = self._read("ListApiKeys", query=self._query(team_id, page_number), request_timeout=request_timeout)
        return _checked_read("ListApiKeys", response, team_id)

    def describe_key(self, team_id, key_id, *, request_timeout=None):
        response = self._read("DescribeApiKey", path={"apiKeyID": key_id}, request_timeout=request_timeout)
        return _checked_read("DescribeApiKey", response, team_id, key_id)

    @staticmethod
    def _value(key, team_id):
        if not _usable(key, team_id):
            raise PreviewTeamKeyError("POP did not confirm the selected Team API key identity and validity")
        value = key.get("apiKeyValue")
        if not _plaintext(value, key.get("apiKeyMask")):
            raise PreviewTeamKeyError("POP did not return a usable plaintext API key; pass api_key explicitly")
        return value

    def get(self, team_id: str, *, request_timeout=None) -> str:
        candidates = _Candidates(team_id)
        while True:
            page = self.list_keys(team_id, page_number=candidates.page_number + 1, request_timeout=request_timeout)
            if not candidates.add(page):
                break
        last_error = None
        for selected in candidates.result():
            key = self.describe_key(team_id, selected, request_timeout=request_timeout)
            try:
                return self._value(key, team_id)
            except PreviewTeamKeyError as exc:
                last_error = exc
        raise last_error

    async def get_async(self, team_id: str, *, request_timeout=None) -> str:
        candidates = _Candidates(team_id)
        while True:
            query = self._query(team_id, candidates.page_number + 1)
            response = await self._read_async("ListApiKeys", query=query, request_timeout=request_timeout)
            if not candidates.add(_checked_read("ListApiKeys", response, team_id)):
                break
        last_error = None
        for selected in candidates.result():
            response = await self._read_async("DescribeApiKey", path={"apiKeyID": selected}, request_timeout=request_timeout)
            try:
                return self._value(_checked_read("DescribeApiKey", response, team_id, selected), team_id)
            except PreviewTeamKeyError as exc:
                last_error = exc
        raise last_error
