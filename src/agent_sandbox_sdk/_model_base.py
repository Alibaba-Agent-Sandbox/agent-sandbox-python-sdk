"""Transport metadata carried by typed control results."""

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Dict, Mapping, Union

from ._common import UNSET, UnsetType


@dataclass(frozen=True, kw_only=True, repr=False)
class ApiMetadata:
    status_code: int
    headers: Dict[str, str]
    request_id: Union[str, UnsetType] = UNSET
    envelope_fields: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))


@dataclass(frozen=True, kw_only=True, repr=False)
class CloudInfo:
    api_metadata: ApiMetadata
    extra_fields: Dict[str, Any] = field(default_factory=dict, repr=False)


@dataclass(frozen=True, kw_only=True, repr=False)
class EmptyOperationResult(CloudInfo):
    """A successful control operation with an empty HTTP response body."""
