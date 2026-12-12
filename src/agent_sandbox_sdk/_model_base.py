"""Transport metadata carried by typed control results."""

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Dict, Mapping, Union

from ._common import UNSET, UnsetType


@dataclass(frozen=True, kw_only=True)
class TemplateWriteReceipt:
    action: str
    template_id: Union[str, UnsetType]
    request_id: Union[str, UnsetType]
    status_code: int


@dataclass(frozen=True, kw_only=True, repr=False)
class ApiMetadata:
    status_code: int
    headers: Dict[str, str]
    request_id: Union[str, UnsetType] = UNSET
    template_writes: tuple[TemplateWriteReceipt, ...] = ()
    header_values: Dict[str, list[str]] = field(default_factory=dict)
    envelope_fields: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))


@dataclass(frozen=True, kw_only=True, repr=False)
class CloudInfo:
    api_metadata: ApiMetadata
    extra_fields: Dict[str, Any] = field(default_factory=dict, repr=False)


@dataclass(frozen=True, kw_only=True, repr=False)
class EmptyOperationResult(CloudInfo):
    """A successful control operation with an empty HTTP response body."""


class OperationSuccessResult(dict[str, str], CloudInfo):
    """Business fields of an acknowledgement, with HTTP metadata accessible separately."""

    def __init__(
        self, *, api_metadata: ApiMetadata, extra_fields: dict[str, Any] | None = None,
        code: str | UnsetType = UNSET, message: str | UnsetType = UNSET,
        request_id: str | UnsetType = UNSET,
    ):
        CloudInfo.__init__(self, api_metadata=api_metadata, extra_fields=extra_fields or {})
        values = (("code", code), ("message", message), ("request_id", request_id))
        super().__init__((key, value) for key, value in values if value is not UNSET)

    @property
    def code(self) -> str | None:
        return self.get("code")

    @property
    def message(self) -> str | None:
        return self.get("message")

    @property
    def request_id(self) -> str | None:
        # An ID carried only in a header remains available for diagnostics.
        value = self.get("request_id", self.api_metadata.request_id)
        return None if value is UNSET else value
