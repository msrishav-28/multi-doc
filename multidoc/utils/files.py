from __future__ import annotations

import hashlib
import mimetypes
import re
from pathlib import Path

ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff"}
ALLOWED_MIME_TYPES = {
    "application/pdf",
    "image/png",
    "image/jpeg",
    "image/tiff",
}


class UploadValidationError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def safe_filename(filename: str) -> str:
    name = Path(filename or "document").name
    stem = Path(name).stem or "document"
    suffix = Path(name).suffix.lower()
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", stem).strip("._-") or "document"
    if suffix and not re.fullmatch(r"\.[A-Za-z0-9]+", suffix):
        suffix = ""
    return f"{stem[:120]}{suffix}"


def sniff_mime(data: bytes, filename: str = "") -> str:
    header = data[:16]
    if header.startswith(b"%PDF"):
        return "application/pdf"
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if header.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if header.startswith(b"II*\x00") or header.startswith(b"MM\x00*"):
        return "image/tiff"
    guessed, _ = mimetypes.guess_type(filename)
    return guessed or "application/octet-stream"


def validate_upload(filename: str, data: bytes, max_bytes: int) -> tuple[str, str]:
    if not data:
        raise UploadValidationError("empty_file", "The uploaded file is empty.")
    if len(data) > max_bytes:
        raise UploadValidationError("file_too_large", "The uploaded file exceeds the configured size limit.")

    clean = safe_filename(filename)
    suffix = Path(clean).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise UploadValidationError("unsupported_extension", "Only PDF, PNG, JPG, JPEG, TIF, and TIFF files are supported.")

    mime_type = sniff_mime(data, clean)
    if mime_type not in ALLOWED_MIME_TYPES:
        raise UploadValidationError("unsupported_mime_type", "The file content does not match a supported document type.")

    expected_groups = {
        "application/pdf": {".pdf"},
        "image/png": {".png"},
        "image/jpeg": {".jpg", ".jpeg"},
        "image/tiff": {".tif", ".tiff"},
    }
    if suffix not in expected_groups[mime_type]:
        raise UploadValidationError("mime_extension_mismatch", "The filename extension does not match the detected file type.")

    return clean, mime_type


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def estimate_tokens(text: str) -> int:
    return max(1, int(len(text.split()) * 1.35)) if text.strip() else 0
