from multidoc.utils.files import UploadValidationError, safe_filename, sniff_mime, validate_upload


def test_safe_filename_removes_paths_and_unsafe_characters():
    assert safe_filename("../Quarterly Report (Final).PDF") == "Quarterly_Report_Final.pdf"


def test_validate_upload_accepts_pdf_signature():
    filename, mime_type = validate_upload("report.pdf", b"%PDF-1.4\n%", 1024)
    assert filename == "report.pdf"
    assert mime_type == "application/pdf"


def test_validate_upload_rejects_extension_mismatch():
    try:
        validate_upload("report.jpg", b"%PDF-1.4\n%", 1024)
    except UploadValidationError as exc:
        assert exc.code == "mime_extension_mismatch"
    else:
        raise AssertionError("Expected UploadValidationError")


def test_sniff_mime_detects_png():
    assert sniff_mime(b"\x89PNG\r\n\x1a\nextra", "x.png") == "image/png"
