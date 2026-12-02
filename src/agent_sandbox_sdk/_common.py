"""Represent a missing API field independently of JSON null."""

from enum import Enum


class UnsetType(Enum):
    UNSET = 0

    def __repr__(self) -> str:
        return "UNSET"


UNSET = UnsetType.UNSET
