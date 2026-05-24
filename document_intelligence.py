from __future__ import annotations

from pathlib import Path

from multidoc.adapters.base import ProcessingOptions
from multidoc.processing.registry import resolve_adapter
from multidoc.utils.files import safe_filename, sha256_bytes, sniff_mime


class DocumentIntelligenceSystem:
    """Compatibility wrapper around the production Multidoc processing engine."""

    def __init__(
        self,
        gpu_id: int = -1,
        batch_size: int = 1,
        use_optimized: bool = False,
        processor_profile: str = "balanced",
    ) -> None:
        self.gpu_id = gpu_id
        self.batch_size = batch_size
        self.use_optimized = use_optimized
        self.processor_profile = processor_profile

    def generate_output(self, image_path: str):
        path = Path(image_path)
        data = path.read_bytes()
        mime_type = sniff_mime(data, path.name)
        adapter, warnings = resolve_adapter(self.processor_profile)
        options = ProcessingOptions(
            document_id="doc_compat",
            original_filename=path.name,
            safe_filename=safe_filename(path.name),
            mime_type=mime_type,
            sha256=sha256_bytes(data),
            processor_profile=self.processor_profile,
        )
        result = adapter.process(path, options)
        result.warnings = [*warnings, *result.warnings]
        return result.model_dump(mode="json")
