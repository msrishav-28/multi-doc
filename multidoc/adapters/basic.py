from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import fitz
from PIL import Image

from multidoc.adapters.base import AdapterError, ProcessingOptions
from multidoc.schemas import (
    BoundingBox,
    CanonicalDocument,
    DocumentStatus,
    DocumentSummary,
    ElementResult,
    ElementType,
    PageResult,
)
from multidoc.utils.chunking import build_chunks


class BasicAdapter:
    name = "basic"
    supported_mime_types = {"application/pdf", "image/png", "image/jpeg", "image/tiff"}
    capabilities = {
        "digital_pdf_text",
        "pdf_page_preview",
        "pdf_text_blocks",
        "image_preview",
        "image_metadata",
        "markdown",
        "chunks",
    }

    @classmethod
    def is_available(cls) -> bool:
        return True

    def process(self, input_path: Path, options: ProcessingOptions) -> CanonicalDocument:
        if options.mime_type == "application/pdf":
            return self._process_pdf(input_path, options)
        if options.mime_type.startswith("image/"):
            return self._process_image(input_path, options)
        raise AdapterError("unsupported_mime_type", f"The basic adapter cannot process {options.mime_type}.")

    def _summary(self, options: ProcessingOptions, page_count: int) -> DocumentSummary:
        return DocumentSummary(
            id=options.document_id,
            filename=options.original_filename,
            mime_type=options.mime_type,
            page_count=page_count,
            status=DocumentStatus.COMPLETED,
            processor_profile=options.processor_profile,
        )

    def _process_pdf(self, input_path: Path, options: ProcessingOptions) -> CanonicalDocument:
        try:
            pdf = fitz.open(input_path)
        except Exception as exc:  # pragma: no cover - parser-specific exceptions vary
            raise AdapterError("pdf_read_failed", "The PDF could not be read.") from exc

        pages_dir = self._pages_dir(options)
        pages: list[PageResult] = []
        elements: list[ElementResult] = []
        warnings: list[str] = []

        try:
            for page_index, page in enumerate(pdf, start=1):
                preview_path = self._render_pdf_page(page, pages_dir, page_index)
                page_elements = self._extract_text_blocks(page, page_index, options.document_id)
                page_markdown = "\n\n".join(element.markdown for element in page_elements).strip()
                page_text = "\n\n".join(element.text for element in page_elements).strip()

                pages.append(
                    PageResult(
                        page_number=page_index,
                        width=float(page.rect.width),
                        height=float(page.rect.height),
                        text=page_text,
                        markdown=page_markdown,
                        image_path=preview_path,
                        metadata={"rotation": page.rotation},
                    )
                )
                elements.extend(page_elements)
        finally:
            pdf.close()

        if not elements:
            warnings.append("No digital text was extracted. Use an OCR-capable processor for scanned documents.")

        chunks = build_chunks(pages, elements)
        for chunk in chunks:
            chunk.id = f"chunk_{options.document_id}_{chunk.ordinal:04d}"
        return CanonicalDocument(
            document=self._summary(options, len(pages)),
            pages=pages,
            elements=elements,
            chunks=chunks,
            warnings=warnings,
            metadata={"adapter": self.name, "sha256": options.sha256},
        )

    def _process_image(self, input_path: Path, options: ProcessingOptions) -> CanonicalDocument:
        pages_dir = self._pages_dir(options)
        try:
            with Image.open(input_path) as image:
                width, height = image.size
                image_format = image.format
                pages_dir.mkdir(parents=True, exist_ok=True)
                preview = pages_dir / "page_0001.png"
                image.convert("RGB").save(preview, "PNG")
        except Exception as exc:  # pragma: no cover - Pillow exceptions vary by file
            raise AdapterError("image_read_failed", "The image could not be read.") from exc

        page = PageResult(
            page_number=1,
            width=float(width),
            height=float(height),
            text="",
            markdown="",
            image_path="pages/page_0001.png",
            metadata={"image_format": image_format},
        )
        return CanonicalDocument(
            document=self._summary(options, 1),
            pages=[page],
            elements=[],
            chunks=[],
            warnings=["The basic processor does not OCR images. Install an OCR adapter for text extraction."],
            metadata={"adapter": self.name, "sha256": options.sha256},
        )

    def _pages_dir(self, options: ProcessingOptions) -> Path:
        pages_dir = options.metadata.get("pages_dir")
        if isinstance(pages_dir, str) and pages_dir.strip():
            return Path(pages_dir)
        return Path.cwd() / "data" / "storage" / options.document_id / "pages"

    def _render_pdf_page(self, page: fitz.Page, pages_dir: Path, page_number: int) -> str | None:
        pages_dir.mkdir(parents=True, exist_ok=True)
        relative = f"pages/page_{page_number:04d}.png"
        output_path = pages_dir / f"page_{page_number:04d}.png"
        try:
            pixmap = page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False)
            pixmap.save(output_path)
            return relative
        except Exception:
            if output_path.exists():
                output_path.unlink(missing_ok=True)
            return None

    def _extract_text_blocks(
        self,
        page: fitz.Page,
        page_number: int,
        document_id: str,
    ) -> list[ElementResult]:
        text_dict: dict[str, Any] = page.get_text("dict", sort=True)
        elements: list[ElementResult] = []
        reading_order = 1

        for block in text_dict.get("blocks", []):
            if block.get("type") != 0:
                continue
            lines = block.get("lines", [])
            text = self._block_text(lines)
            if not text:
                continue
            bbox_values = block.get("bbox")
            bbox = None
            if bbox_values and len(bbox_values) == 4:
                x0, y0, x1, y1 = [float(value) for value in bbox_values]
                bbox = BoundingBox(x=x0, y=y0, width=max(0.0, x1 - x0), height=max(0.0, y1 - y0))

            element_type = self._classify_block(text, lines, reading_order)
            elements.append(
                ElementResult(
                    id=f"el_{document_id}_{page_number:04d}_{reading_order:03d}",
                    page_number=page_number,
                    reading_order=reading_order,
                    type=element_type,
                    bbox=bbox,
                    text=text,
                    markdown=self._markdown_for_block(text, element_type),
                    source_adapter=self.name,
                    confidence=1.0,
                    metadata={"block_number": block.get("number")},
                )
            )
            reading_order += 1
        return elements

    def _block_text(self, lines: list[dict[str, Any]]) -> str:
        rendered_lines: list[str] = []
        for line in lines:
            spans = line.get("spans", [])
            line_text = "".join(str(span.get("text", "")) for span in spans)
            line_text = re.sub(r"\s+", " ", line_text).strip()
            if line_text:
                rendered_lines.append(line_text)
        return "\n".join(rendered_lines).strip()

    def _classify_block(
        self,
        text: str,
        lines: list[dict[str, Any]],
        reading_order: int,
    ) -> ElementType:
        max_size = 0.0
        for line in lines:
            for span in line.get("spans", []):
                try:
                    max_size = max(max_size, float(span.get("size", 0)))
                except (TypeError, ValueError):
                    continue
        if reading_order == 1 and len(text) <= 140 and (max_size >= 15 or len(text.splitlines()) <= 2):
            return ElementType.TITLE
        if max_size >= 14 and len(text) <= 180:
            return ElementType.HEADING
        if self._looks_like_list(text):
            return ElementType.LIST
        return ElementType.PARAGRAPH

    def _looks_like_list(self, text: str) -> bool:
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        if len(lines) < 2:
            return False
        markers = 0
        for line in lines:
            if re.match(r"^(\d+[\.)]|[-*•])\s+", line):
                markers += 1
        return markers >= max(2, len(lines) // 2)

    def _markdown_for_block(self, text: str, element_type: ElementType) -> str:
        if element_type == ElementType.TITLE:
            return f"# {self._single_line(text)}"
        if element_type == ElementType.HEADING:
            return f"## {self._single_line(text)}"
        return text

    def _single_line(self, text: str) -> str:
        return re.sub(r"\s+", " ", text).strip()
