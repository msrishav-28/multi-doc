from __future__ import annotations

import importlib.util
from pathlib import Path

from multidoc.adapters.base import AdapterError, ProcessingOptions
from multidoc.adapters.basic import BasicAdapter
from multidoc.schemas import CanonicalDocument


class MarkerAdapter:
    name = "marker"
    supported_mime_types = {"application/pdf"}
    capabilities = {"markdown", "layout", "tables"}

    @classmethod
    def is_available(cls) -> bool:
        return importlib.util.find_spec("marker") is not None

    def process(self, input_path: Path, options: ProcessingOptions) -> CanonicalDocument:
        if not self.is_available():
            raise AdapterError("adapter_unavailable", "Marker is not installed.")
        raise AdapterError(
            "adapter_not_configured",
            "Marker is installed but this v1 requires explicit adapter wiring before production use.",
        )


class PaddleOCRAdapter:
    name = "paddleocr"
    supported_mime_types = {"application/pdf", "image/png", "image/jpeg", "image/tiff"}
    capabilities = {"ocr", "layout", "tables", "formulas", "charts"}

    @classmethod
    def is_available(cls) -> bool:
        return importlib.util.find_spec("paddleocr") is not None

    def process(self, input_path: Path, options: ProcessingOptions) -> CanonicalDocument:
        if not self.is_available():
            raise AdapterError("adapter_unavailable", "PaddleOCR is not installed.")
        raise AdapterError(
            "adapter_not_configured",
            "PaddleOCR is installed but PP-StructureV3 runtime wiring is not configured in this v1.",
        )


class SuryaAdapter:
    name = "surya"
    supported_mime_types = {"application/pdf", "image/png", "image/jpeg", "image/tiff"}
    capabilities = {"ocr", "layout", "tables"}

    @classmethod
    def is_available(cls) -> bool:
        return importlib.util.find_spec("surya") is not None

    def process(self, input_path: Path, options: ProcessingOptions) -> CanonicalDocument:
        if not self.is_available():
            raise AdapterError("adapter_unavailable", "Surya is not installed.")
        raise AdapterError(
            "adapter_not_configured",
            "Surya is installed but runtime wiring is not configured in this v1.",
        )


class OCRFallbackAdapter(BasicAdapter):
    name = "basic"
