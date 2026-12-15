"""Lazy cursor pagination preserving the original Team and filters."""

from __future__ import annotations

from asyncio import Lock as AsyncLock
from copy import deepcopy
from dataclasses import replace
from threading import Lock
from typing import Dict, Generic, List, Optional, TypeVar

from e2b import SandboxException

from ._common import UNSET
from ._transport import _headers


ItemT = TypeVar("ItemT")
PageT = TypeVar("PageT")


class PaginationContractError(Exception):
    def __init__(self, message, last_result):
        super().__init__(message)
        self.message = message
        self.details = {}
        self.last_result = last_result
        self.request_id = last_result.api_metadata.request_id


class _PageState(Generic[ItemT, PageT]):
    def __init__(self, items, read, arguments):
        self._items = items
        self._read = read
        self._arguments = arguments
        # The cursor advances, but the original query remains available before and after fetch.
        self._query = {key: value for key, value in arguments.items()
                       if key not in ("api_headers", "request_timeout") and value is not UNSET}
        self._prefix = arguments.get("prefix", UNSET)
        if self._prefix is not UNSET and not isinstance(self._prefix, str):
            raise TypeError("prefix must be a string")
        self._seen = set()
        self.has_next = True
        token = arguments.get("next_token", UNSET)
        self.next_token = None if token is UNSET else token
        if self.next_token is not None:
            self._seen.add(self.next_token)
        elif items == "custom_domains" and "page_number" in self._query:
            self._seen.add(self._query["page_number"])
        self.last_result = UNSET
        self.last_metadata = UNSET
        self.pagination_error = None

    @property
    def query(self):
        """A copy of this paginator's original business arguments, including its initial cursor."""
        return deepcopy(self._query)

    @property
    def limit(self):
        """The requested page size, or UNSET when the service chooses its default."""
        return self._query.get("max_results", UNSET)

    @property
    def name(self):
        """The requested name filter, when supplied."""
        return self._query.get("name", UNSET)

    @property
    def sandbox_id(self):
        """The requested source sandbox ID for a snapshot listing, when supplied."""
        return self._query.get("sandbox_id", UNSET)

    def _request(self, timeout, headers):
        if not self.has_next:
            raise SandboxException("The paginator is exhausted")
        list_headers = self._arguments["api_headers"]
        return {
            **self._arguments,
            "request_timeout": self._arguments["request_timeout"] if timeout is None else timeout,
            "api_headers": list_headers if headers is None else _headers(list_headers) | _headers(headers),
        }

    def _fail(self, message):
        self.has_next = False
        self.next_token = None
        self.pagination_error = PaginationContractError(message, self.last_result)
        raise self.pagination_error

    def _advance(self, result):
        self.last_result = result
        self.last_metadata = result.api_metadata
        items = getattr(result, self._items)
        if not isinstance(items, list):
            self._fail("The service omitted the list of items")
        if self._prefix is not UNSET and self._prefix:
            items = [item for item in items if isinstance(item.name, str) and item.name.startswith(self._prefix)]
            self.last_result = replace(result, templates=items)
        token = result.next_token
        if token is UNSET or token is None or token == "":
            if self._items == "custom_domains":
                number, size, total = result.page_number, result.page_size, result.total
                numeric = all(type(x) is int for x in (number, size, total))
                if numeric and number > 0 and size > 0 and number * size < total:
                    if number + 1 in self._seen:
                        self._fail("The service returned a previously used domain page")
                    self._seen.add(number + 1)
                    self._arguments.update(page_number=number + 1, page_size=size, next_token=UNSET, max_results=UNSET)
                    self.next_token = None
                    return items
                if result.has_more is True:
                    self._fail("The service reported more domains without a usable next page")
            self.has_next = False
            self.next_token = None
        else:
            if token in self._seen:
                self._fail("The service returned a previously used cursor")
            self._seen.add(token)
            self.next_token = token
            self._arguments["next_token"] = token
            if self._items == "custom_domains":
                self._arguments.update(page_number=UNSET, page_size=UNSET)
        return items


class CloudPaginator(_PageState[ItemT, PageT]):
    def __init__(self, items, read, arguments):
        super().__init__(items, read, arguments)
        self._lock = Lock()

    def next_items(self, *, request_timeout: Optional[float] = None,
                   api_headers: Optional[Dict[str, str]] = None) -> List[ItemT]:
        with self._lock:
            return self._advance(self._read(self._request(request_timeout, api_headers)))


class AsyncCloudPaginator(_PageState[ItemT, PageT]):
    def __init__(self, items, read, arguments):
        super().__init__(items, read, arguments)
        self._lock = AsyncLock()

    async def next_items(self, *, request_timeout: Optional[float] = None,
                         api_headers: Optional[Dict[str, str]] = None) -> List[ItemT]:
        async with self._lock:
            return self._advance(await self._read(self._request(request_timeout, api_headers)))
