"""Lazy single-page reads with the service's cursor or page-number contract."""

from __future__ import annotations

from asyncio import Lock as AsyncLock
from threading import Lock
from typing import Dict, Generic, List, Optional, TypeVar

from e2b import SandboxException

from ._common import UNSET


ItemT = TypeVar("ItemT")
PageT = TypeVar("PageT")


class PaginationContractError(Exception):
    def __init__(self, message, last_result):
        super().__init__(message)
        self.message = message
        self.details = {}
        self.last_result = last_result


class _PageState(Generic[ItemT, PageT]):
    def __init__(self, items, read, arguments):
        self._items = items
        self._read = read
        self._arguments = arguments
        self._seen = set()
        self._page_numbered = "page_number" in arguments
        self.has_next = True
        token = arguments.get("next_token", UNSET)
        self.next_token = None if token is UNSET else token
        if self.next_token is not None:
            self._seen.add(self.next_token)
        self.last_result = UNSET
        self.last_metadata = UNSET
        self.pagination_error = None

    def _request(self, timeout, headers):
        if not self.has_next:
            raise SandboxException("The paginator is exhausted")
        return {
            **self._arguments,
            "request_timeout": self._arguments["request_timeout"] if timeout is None else timeout,
            "api_headers": self._arguments["api_headers"] if headers is None else headers,
        }

    def _fail(self, message):
        self.has_next = False
        self.pagination_error = PaginationContractError(message, self.last_result)
        raise self.pagination_error

    def _advance(self, result):
        self.last_result = result
        self.last_metadata = result.api_metadata
        items = getattr(result, self._items)
        if not isinstance(items, list):
            self._fail("The service omitted the list of items")
        if self._page_numbered:
            number, size, total = result.page_number, result.page_size, result.total
            if not all(type(v) is int for v in (number, size, total)) or number < 1 or size < 1 or total < 0:
                self._fail("The response must include a positive page number, positive page size and nonnegative total")
            requested = self._arguments.get("page_number", UNSET)
            if requested is not UNSET and number < requested:
                self._fail("The service returned a previous page number")
            self.has_next = number * size < total
            if self.has_next:
                self._arguments["page_number"] = number + 1
        else:
            token = result.next_token
            if token is UNSET or token is None or token == "":
                if getattr(result, "has_more", UNSET) is True:
                    self._fail("The service indicated another page without providing a cursor")
                self.has_next = False
                self.next_token = None
            else:
                if token in self._seen:
                    self._fail("The service returned a previously used cursor")
                self._seen.add(token)
                self.next_token = token
                self._arguments["next_token"] = token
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
