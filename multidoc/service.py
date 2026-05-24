from __future__ import annotations

import time
import uuid
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from multidoc.adapters.base import AdapterError, ProcessingOptions
from multidoc.config import Settings, get_settings
from multidoc.models import Chunk, Document, Element, Page, ProcessingJob
from multidoc.processing.registry import resolve_adapter
from multidoc.schemas import CanonicalDocument, DocumentStatus, JobStatus
from multidoc.storage import DocumentStorage
from multidoc.utils.files import UploadValidationError, safe_filename, sha256_bytes, validate_upload


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:24]}"


class DocumentService:
    def __init__(
        self,
        session: Session,
        settings: Settings | None = None,
        storage: DocumentStorage | None = None,
    ) -> None:
        self.session = session
        self.settings = settings or get_settings()
        self.storage = storage or DocumentStorage(self.settings)

    def create_document(
        self,
        filename: str,
        content: bytes,
        processor_profile: str | None = None,
    ) -> tuple[Document, ProcessingJob]:
        clean_name, mime_type = validate_upload(filename, content, self.settings.max_upload_bytes)
        document_id = new_id("doc")
        safe_name = f"{document_id}_{safe_filename(clean_name)}"
        profile = processor_profile or self.settings.default_processor
        digest = sha256_bytes(content)

        self.storage.save_original(document_id, safe_name, content)
        document = Document(
            id=document_id,
            original_filename=clean_name,
            safe_filename=safe_name,
            mime_type=mime_type,
            size_bytes=len(content),
            sha256=digest,
            status=DocumentStatus.QUEUED.value,
            processor_profile=profile,
        )
        job = ProcessingJob(
            id=new_id("job"),
            document_id=document_id,
            status=JobStatus.QUEUED.value,
            progress_percent=0,
            current_step="queued",
        )
        self.session.add_all([document, job])
        self.session.commit()
        return document, job

    def create_reprocess_job(self, document_id: str, processor_profile: str | None = None) -> ProcessingJob:
        document = self.get_document(document_id)
        document.status = DocumentStatus.QUEUED.value
        document.processor_profile = processor_profile or document.processor_profile
        document.error_code = None
        document.error_message = None
        document.updated_at = datetime.now(UTC)
        job = ProcessingJob(
            id=new_id("job"),
            document_id=document_id,
            status=JobStatus.QUEUED.value,
            progress_percent=0,
            current_step="queued",
        )
        self.session.add(job)
        self.session.commit()
        return job

    def get_document(self, document_id: str) -> Document:
        document = self.session.get(Document, document_id)
        if document is None:
            raise KeyError(document_id)
        return document

    def get_job(self, job_id: str) -> ProcessingJob:
        job = self.session.get(ProcessingJob, job_id)
        if job is None:
            raise KeyError(job_id)
        return job

    def list_documents(self, status: str | None = None, q: str | None = None, limit: int = 50, offset: int = 0):
        stmt = select(Document).order_by(Document.created_at.desc()).limit(limit).offset(offset)
        if status:
            stmt = stmt.where(Document.status == status)
        if q:
            stmt = stmt.where(Document.original_filename.ilike(f"%{q}%"))
        return list(self.session.scalars(stmt))

    def latest_job(self, document_id: str) -> ProcessingJob | None:
        stmt = (
            select(ProcessingJob)
            .where(ProcessingJob.document_id == document_id)
            .order_by(ProcessingJob.started_at.desc().nullslast(), ProcessingJob.id.desc())
            .limit(1)
        )
        return self.session.scalars(stmt).first()

    def process_job(self, job_id: str) -> CanonicalDocument:
        job = self.get_job(job_id)
        document = self.get_document(job.document_id)
        started = time.monotonic()
        now = datetime.now(UTC)

        job.status = JobStatus.RUNNING.value
        job.started_at = now
        job.current_step = "processing"
        job.progress_percent = 10
        document.status = DocumentStatus.PROCESSING.value
        document.updated_at = now
        self.session.commit()

        adapter_warnings: list[str] = []
        try:
            adapter, adapter_warnings = resolve_adapter(document.processor_profile)
            original_path = self.storage.original_path(document.id, document.safe_filename)
            options = ProcessingOptions(
                document_id=document.id,
                original_filename=document.original_filename,
                safe_filename=document.safe_filename,
                mime_type=document.mime_type,
                sha256=document.sha256,
                processor_profile=document.processor_profile,
                metadata={
                    "pages_dir": str(self.storage.pages_dir(document.id)),
                    "assets_dir": str(self.storage.document_dir(document.id) / "assets"),
                },
            )
            result = adapter.process(Path(original_path), options)
            result.warnings = [*adapter_warnings, *result.warnings]
            result.document.created_at = document.created_at
            result.document.status = DocumentStatus.COMPLETED
            self._replace_results(document.id, result)
            self.storage.write_artifacts(result)

            completed = datetime.now(UTC)
            document.status = DocumentStatus.COMPLETED.value
            document.page_count = result.document.page_count
            document.completed_at = completed
            document.updated_at = completed
            document.error_code = None
            document.error_message = None
            job.status = JobStatus.SUCCEEDED.value
            job.progress_percent = 100
            job.current_step = "completed"
            job.completed_at = completed
            job.error_code = None
            job.error_message = None
            job.warnings_json = result.warnings
            job.timings_json = {"total_seconds": round(time.monotonic() - started, 3)}
            self.session.commit()
            return result
        except UploadValidationError:
            raise
        except AdapterError as exc:
            self._mark_failed(document, job, exc.code, exc.message, started, adapter_warnings)
            raise
        except Exception as exc:
            self.session.rollback()
            self._mark_failed(document, job, "processing_failed", "Document processing failed.", started, adapter_warnings)
            raise AdapterError("processing_failed", "Document processing failed.") from exc

    def process_next_queued_job(self) -> str | None:
        stmt = select(ProcessingJob).where(ProcessingJob.status == JobStatus.QUEUED.value).order_by(ProcessingJob.id).limit(1)
        job = self.session.scalars(stmt).first()
        if job is None:
            return None
        self.process_job(job.id)
        return job.id

    def _replace_results(self, document_id: str, result: CanonicalDocument) -> None:
        self.session.execute(delete(Page).where(Page.document_id == document_id))
        self.session.execute(delete(Element).where(Element.document_id == document_id))
        self.session.execute(delete(Chunk).where(Chunk.document_id == document_id))

        for page in result.pages:
            self.session.add(
                Page(
                    id=new_id("page"),
                    document_id=document_id,
                    page_number=page.page_number,
                    width=page.width,
                    height=page.height,
                    text=page.text,
                    markdown=page.markdown,
                    image_path=page.image_path,
                    metadata_json=page.metadata,
                )
            )
        for element in result.elements:
            self.session.add(
                Element(
                    id=element.id,
                    document_id=document_id,
                    page_number=element.page_number,
                    reading_order=element.reading_order,
                    type=element.type.value,
                    bbox_json=element.bbox.model_dump(mode="json") if element.bbox else None,
                    text=element.text,
                    markdown=element.markdown,
                    html=element.html,
                    language=element.language,
                    confidence=element.confidence,
                    source_adapter=element.source_adapter,
                    metadata_json=element.metadata,
                )
            )
        for chunk in result.chunks:
            self.session.add(
                Chunk(
                    id=chunk.id,
                    document_id=document_id,
                    ordinal=chunk.ordinal,
                    text=chunk.text,
                    markdown=chunk.markdown,
                    page_start=chunk.page_start,
                    page_end=chunk.page_end,
                    element_ids_json=chunk.element_ids,
                    token_estimate=chunk.token_estimate,
                    metadata_json=chunk.metadata,
                )
            )

    def _mark_failed(
        self,
        document: Document,
        job: ProcessingJob,
        code: str,
        message: str,
        started: float,
        warnings: list[str],
    ) -> None:
        completed = datetime.now(UTC)
        document.status = DocumentStatus.FAILED.value
        document.error_code = code
        document.error_message = message
        document.updated_at = completed
        job.status = JobStatus.FAILED.value
        job.progress_percent = 100
        job.current_step = "failed"
        job.completed_at = completed
        job.error_code = code
        job.error_message = message
        job.warnings_json = warnings
        job.timings_json = {"total_seconds": round(time.monotonic() - started, 3)}
        self.session.commit()

    def delete_document(self, document_id: str) -> None:
        document = self.get_document(document_id)
        self.session.delete(document)
        self.session.commit()
        self.storage.delete_document(document_id)
