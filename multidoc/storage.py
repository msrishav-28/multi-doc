from __future__ import annotations

import json
import shutil
import zipfile
from io import BytesIO
from pathlib import Path

from multidoc.config import Settings, get_settings
from multidoc.schemas import CanonicalDocument


class DocumentStorage:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.root = self.settings.storage_dir
        self.root.mkdir(parents=True, exist_ok=True)

    def document_dir(self, document_id: str) -> Path:
        return self.root / document_id

    def original_dir(self, document_id: str) -> Path:
        return self.document_dir(document_id) / "original"

    def artifacts_dir(self, document_id: str) -> Path:
        return self.document_dir(document_id) / "artifacts"

    def pages_dir(self, document_id: str) -> Path:
        return self.document_dir(document_id) / "pages"

    def original_path(self, document_id: str, safe_filename: str) -> Path:
        return self.original_dir(document_id) / safe_filename

    def save_original(self, document_id: str, safe_filename: str, data: bytes) -> Path:
        path = self.original_path(document_id, safe_filename)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def write_artifacts(self, result: CanonicalDocument) -> None:
        artifact_dir = self.artifacts_dir(result.document.id)
        artifact_dir.mkdir(parents=True, exist_ok=True)
        document_json = result.model_dump(mode="json")
        (artifact_dir / "document.json").write_text(
            json.dumps(document_json, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        markdown = "\n\n".join(page.markdown for page in result.pages if page.markdown).strip()
        if not markdown:
            markdown = "\n\n".join(chunk.markdown for chunk in result.chunks if chunk.markdown).strip()
        (artifact_dir / "document.md").write_text(markdown, encoding="utf-8")
        with (artifact_dir / "chunks.jsonl").open("w", encoding="utf-8") as handle:
            for chunk in result.chunks:
                handle.write(json.dumps(chunk.model_dump(mode="json"), ensure_ascii=False) + "\n")
        (artifact_dir / "metadata.json").write_text(
            json.dumps(
                {
                    "warnings": result.warnings,
                    "metadata": result.metadata,
                    "processor_profile": result.document.processor_profile,
                    "page_count": result.document.page_count,
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

    def read_artifact(self, document_id: str, name: str) -> bytes:
        allowed = {"document.json", "document.md", "chunks.jsonl", "metadata.json"}
        if name not in allowed:
            raise FileNotFoundError(name)
        return (self.artifacts_dir(document_id) / name).read_bytes()

    def build_zip(self, document_id: str) -> bytes:
        memory = BytesIO()
        artifact_dir = self.artifacts_dir(document_id)
        with zipfile.ZipFile(memory, "w", zipfile.ZIP_DEFLATED) as archive:
            for artifact in ("document.json", "document.md", "chunks.jsonl", "metadata.json"):
                path = artifact_dir / artifact
                if path.exists():
                    archive.write(path, artifact)
        return memory.getvalue()

    def resolve_relative_path(self, document_id: str, relative_path: str) -> Path:
        normalized = Path(relative_path)
        if normalized.is_absolute() or ".." in normalized.parts:
            raise FileNotFoundError(relative_path)
        root = self.document_dir(document_id).resolve()
        target = (root / normalized).resolve()
        if root not in target.parents and target != root:
            raise FileNotFoundError(relative_path)
        return target

    def delete_document(self, document_id: str) -> None:
        shutil.rmtree(self.document_dir(document_id), ignore_errors=True)
