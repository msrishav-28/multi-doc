from __future__ import annotations

from dataclasses import dataclass

from multidoc.adapters.base import DocumentAdapter
from multidoc.adapters.basic import BasicAdapter
from multidoc.adapters.docling_adapter import DoclingAdapter
from multidoc.adapters.optional import MarkerAdapter, PaddleOCRAdapter, SuryaAdapter


@dataclass(frozen=True)
class AdapterInfo:
    name: str
    available: bool
    capabilities: list[str]
    supported_mime_types: list[str]


def all_adapter_classes() -> list[type[DocumentAdapter]]:
    return [BasicAdapter, DoclingAdapter, PaddleOCRAdapter, SuryaAdapter, MarkerAdapter]


def adapter_capabilities() -> list[AdapterInfo]:
    return [
        AdapterInfo(
            name=adapter_cls.name,
            available=adapter_cls.is_available(),
            capabilities=sorted(adapter_cls.capabilities),
            supported_mime_types=sorted(adapter_cls.supported_mime_types),
        )
        for adapter_cls in all_adapter_classes()
    ]


def resolve_adapter(profile: str) -> tuple[DocumentAdapter, list[str]]:
    normalized = (profile or "balanced").strip().lower()
    warnings: list[str] = []

    if normalized == "basic":
        return BasicAdapter(), warnings

    if normalized == "balanced":
        if DoclingAdapter.is_available():
            return DoclingAdapter(), warnings
        warnings.append("Docling is not installed; balanced profile fell back to the basic processor.")
        return BasicAdapter(), warnings

    if normalized == "ocr-heavy":
        for adapter_cls in (PaddleOCRAdapter, SuryaAdapter):
            if adapter_cls.is_available():
                return adapter_cls(), warnings
        warnings.append("No OCR-heavy adapter is installed; ocr-heavy profile fell back to the basic processor.")
        return BasicAdapter(), warnings

    if normalized == "markdown-heavy":
        if MarkerAdapter.is_available():
            return MarkerAdapter(), warnings
        warnings.append("Marker is not installed; markdown-heavy profile fell back to the basic processor.")
        return BasicAdapter(), warnings

    warnings.append(f"Unknown processor profile '{profile}'; fell back to the basic processor.")
    return BasicAdapter(), warnings
