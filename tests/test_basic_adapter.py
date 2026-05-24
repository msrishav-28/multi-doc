from pathlib import Path

import fitz
from pypdf import PdfWriter

from multidoc.adapters.base import ProcessingOptions
from multidoc.adapters.basic import BasicAdapter


def test_basic_adapter_processes_blank_pdf(tmp_path: Path):
    pdf_path = tmp_path / "blank.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    with pdf_path.open("wb") as handle:
        writer.write(handle)

    result = BasicAdapter().process(
        pdf_path,
        ProcessingOptions(
            document_id="doc_test",
            original_filename="blank.pdf",
            safe_filename="blank.pdf",
            mime_type="application/pdf",
            sha256="abc",
            processor_profile="basic",
        ),
    )

    assert result.document.page_count == 1
    assert result.pages[0].page_number == 1
    assert "No digital text" in " ".join(result.warnings)


def test_basic_adapter_extracts_pdf_blocks_and_preview(tmp_path: Path):
    pdf_path = tmp_path / "text.pdf"
    pages_dir = tmp_path / "pages"
    doc = fitz.open()
    page = doc.new_page(width=612, height=792)
    page.insert_text((72, 96), "Quarterly Knowledge Report", fontsize=18)
    page.insert_text((72, 132), "Revenue increased because support articles were consolidated.", fontsize=11)
    doc.save(pdf_path)
    doc.close()

    result = BasicAdapter().process(
        pdf_path,
        ProcessingOptions(
            document_id="doc_text",
            original_filename="text.pdf",
            safe_filename="text.pdf",
            mime_type="application/pdf",
            sha256="abc",
            processor_profile="basic",
            metadata={"pages_dir": str(pages_dir)},
        ),
    )

    assert result.document.page_count == 1
    assert result.pages[0].image_path == "pages/page_0001.png"
    assert (pages_dir / "page_0001.png").exists()
    assert "Quarterly Knowledge Report" in result.pages[0].markdown
    assert result.elements
    assert result.chunks
