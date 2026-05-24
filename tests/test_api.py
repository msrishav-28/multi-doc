from pathlib import Path

import fitz
from fastapi.testclient import TestClient

from multidoc.api.app import app


def make_pdf(path: Path) -> bytes:
    doc = fitz.open()
    page = doc.new_page(width=300, height=300)
    page.insert_text((36, 72), "API smoke document", fontsize=14)
    doc.save(path)
    doc.close()
    return path.read_bytes()


def test_health_and_capabilities():
    client = TestClient(app)
    assert client.get("/api/health").status_code == 200
    capabilities = client.get("/api/capabilities").json()
    assert "basic" in [processor["name"] for processor in capabilities["processors"]]


def test_upload_process_and_export_pdf(tmp_path: Path):
    client = TestClient(app)
    pdf_bytes = make_pdf(tmp_path / "sample.pdf")
    response = client.post(
        "/api/documents",
        files={"file": ("sample.pdf", pdf_bytes, "application/pdf")},
        data={"processor_profile": "basic"},
    )

    assert response.status_code == 200, response.text
    document_id = response.json()["document_id"]

    document = client.get(f"/api/documents/{document_id}").json()
    assert document["status"] in {"completed", "failed", "processing", "queued"}

    # BackgroundTasks run inside TestClient response handling, so this should be completed.
    document = client.get(f"/api/documents/{document_id}").json()
    assert document["status"] == "completed"

    export = client.get(f"/api/documents/{document_id}/export?format=json")
    assert export.status_code == 200
    assert export.json()["document"]["id"] == document_id

    pages = client.get(f"/api/documents/{document_id}/pages").json()["items"]
    assert pages[0]["image_url"]
    page_image = client.get(pages[0]["image_url"])
    assert page_image.status_code == 200
    assert page_image.headers["content-type"] == "image/png"
