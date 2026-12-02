"""Explicit local inputs for SDK methods that accept bytes, text or an open file."""

import base64
import binascii
from contextlib import contextmanager
from pathlib import Path
from typing import BinaryIO, ContextManager, Iterator, Optional, Union, overload


@contextmanager
def _open_binary(file_path: Union[str, Path]) -> Iterator[BinaryIO]:
    with Path(file_path).open("rb") as stream:
        yield stream


class FileContent:
    """Prepare a local value before passing it to an ordinary SDK parameter."""

    @staticmethod
    @overload
    def from_path(file_path: Union[str, Path], *, encoding: None = None) -> bytes: ...

    @staticmethod
    @overload
    def from_path(file_path: Union[str, Path], *, encoding: str) -> str: ...

    @staticmethod
    def from_path(
        file_path: Union[str, Path], *, encoding: Optional[str] = None
    ) -> Union[bytes, str]:
        """Read one local file. An explicit encoding preserves its original newlines."""
        content = Path(file_path).read_bytes()
        return content if encoding is None else content.decode(encoding)

    @staticmethod
    @overload
    def from_base64(base64_data: Union[str, bytes], *, encoding: None = None) -> bytes: ...

    @staticmethod
    @overload
    def from_base64(base64_data: Union[str, bytes], *, encoding: str) -> str: ...

    @staticmethod
    def from_base64(
        base64_data: Union[str, bytes], *, encoding: Optional[str] = None
    ) -> Union[bytes, str]:
        """Decode standard padded Base64 once and optionally decode the resulting bytes."""
        raw = base64_data.encode("ascii") if isinstance(base64_data, str) else base64_data
        if len(raw) % 4 or raw.endswith(b"==="):
            raise binascii.Error("Invalid Base64 padding")
        content = base64.b64decode(raw, validate=True)
        return content if encoding is None else content.decode(encoding)

    @staticmethod
    def open(file_path: Union[str, Path]) -> ContextManager[BinaryIO]:
        """Open one binary stream on entering the context and close it on exit."""
        return _open_binary(file_path)
