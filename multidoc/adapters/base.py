from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

from multidoc.schemas import CanonicalDocument


class AdapterError(RuntimeError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(frozen=True)
class ProcessingOptions:
    document_id: str
    original_filename: str
    safe_filename: str
    mime_type: str
    sha256: str
    processor_profile: str
    metadata: dict[str, object] = field(default_factory=dict)


class DocumentAdapter(Protocol):
    name: str
    supported_mime_types: set[str]
    capabilities: set[str]

    @classmethod
    def is_available(cls) -> bool: ...

    def process(self, input_path: Path, options: ProcessingOptions) -> CanonicalDocument: ...
