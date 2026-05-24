from __future__ import annotations

import importlib.util
from pathlib import Path

from multidoc.adapters.base import AdapterError, ProcessingOptions
from multidoc.adapters.basic import BasicAdapter
from multidoc.schemas import CanonicalDocument


class DoclingAdapter:
    name = "docling"
    supported_mime_types = {"application/pdf", "image/png", "image/jpeg", "image/tiff"}
    capabilities = {"layout", "tables", "markdown", "structured_document"}

    @classmethod
    def is_available(cls) -> bool:
        return importlib.util.find_spec("docling") is not None

    def process(self, input_path: Path, options: ProcessingOptions) -> CanonicalDocument:
        if not self.is_available():
            raise AdapterError("adapter_unavailable", "Docling is not installed.")

        try:
            from docling.document_converter import DocumentConverter

            converted = DocumentConverter().convert(str(input_path))
            doc = converted.document
            markdown = doc.export_to_markdown()
        except Exception as exc:
            raise AdapterError("docling_failed", "Docling failed to process the document.") from exc

        base = BasicAdapter().process(input_path, options)
        if markdown.strip():
            base.pages = [
                page.model_copy(update={"markdown": markdown.strip(), "text": page.text or markdown.strip()})
                if index == 0
                else page
                for index, page in enumerate(base.pages)
            ]
            if base.elements:
                base.elements[0] = base.elements[0].model_copy(
                    update={"markdown": markdown.strip(), "text": markdown.strip(), "source_adapter": self.name}
                )
            base.chunks = []
            from multidoc.utils.chunking import build_chunks

            base.chunks = build_chunks(base.pages, base.elements)
        base.metadata["adapter"] = self.name
        base.warnings.append("Docling adapter is enabled; canonical element mapping is conservative in this v1.")
        return base
