from __future__ import annotations

from multidoc.schemas import ChunkResult, ElementResult, PageResult
from multidoc.utils.files import estimate_tokens


def build_chunks(
    pages: list[PageResult],
    elements: list[ElementResult],
    target_words: int = 450,
) -> list[ChunkResult]:
    chunks: list[ChunkResult] = []
    buffer: list[str] = []
    buffer_pages: list[int] = []
    buffer_elements: list[str] = []
    ordinal = 1

    by_page: dict[int, list[ElementResult]] = {}
    for element in elements:
        by_page.setdefault(element.page_number, []).append(element)

    def flush() -> None:
        nonlocal ordinal
        text = "\n\n".join(part.strip() for part in buffer if part.strip()).strip()
        if not text:
            buffer.clear()
            buffer_pages.clear()
            buffer_elements.clear()
            return
        chunks.append(
            ChunkResult(
                id=f"chunk_{ordinal:04d}",
                ordinal=ordinal,
                text=text,
                markdown=text,
                page_start=min(buffer_pages),
                page_end=max(buffer_pages),
                element_ids=list(dict.fromkeys(buffer_elements)),
                token_estimate=estimate_tokens(text),
            )
        )
        ordinal += 1
        buffer.clear()
        buffer_pages.clear()
        buffer_elements.clear()

    for page in pages:
        page_elements = sorted(by_page.get(page.page_number, []), key=lambda item: item.reading_order)
        if page_elements:
            for element in page_elements:
                content = element.markdown or element.text
                if not content.strip():
                    continue
                if sum(len(part.split()) for part in buffer) + len(content.split()) > target_words:
                    flush()
                buffer.append(content)
                buffer_pages.append(page.page_number)
                buffer_elements.append(element.id)
        elif page.markdown or page.text:
            content = page.markdown or page.text
            if sum(len(part.split()) for part in buffer) + len(content.split()) > target_words:
                flush()
            buffer.append(content)
            buffer_pages.append(page.page_number)
    flush()
    return chunks
