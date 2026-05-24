from __future__ import annotations

import logging
from pathlib import Path

from fastapi import (
    BackgroundTasks,
    Depends,
    FastAPI,
    File,
    Form,
    HTTPException,
    Response,
    UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy.orm import Session

from multidoc import __version__
from multidoc.api.auth import clear_session_cookie, create_session_cookie, require_auth
from multidoc.config import Settings, get_settings
from multidoc.db import get_session, init_db
from multidoc.models import Chunk, Document, Element, Page
from multidoc.processing.registry import adapter_capabilities
from multidoc.service import DocumentService
from multidoc.storage import DocumentStorage
from multidoc.utils.files import UploadValidationError

logger = logging.getLogger(__name__)


class LoginRequest(BaseModel):
    password: str


class ReprocessRequest(BaseModel):
    processor_profile: str | None = None


def create_app() -> FastAPI:
    init_db()
    app = FastAPI(title="Multidoc", version=__version__)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/api/health")
    def health(settings: Settings = Depends(get_settings)) -> dict[str, object]:
        storage_ok = settings.storage_dir.exists() or settings.storage_dir.parent.exists()
        return {"status": "ok", "version": __version__, "storage": "ok" if storage_ok else "missing"}

    @app.get("/api/capabilities")
    def capabilities(settings: Settings = Depends(get_settings)) -> dict[str, object]:
        return {
            "version": __version__,
            "processors": [info.__dict__ for info in adapter_capabilities()],
            "profiles": ["basic", "balanced", "ocr-heavy", "markdown-heavy"],
            "default_processor": settings.default_processor,
            "enabled_file_types": ["pdf", "png", "jpg", "jpeg", "tif", "tiff"],
            "max_upload_mb": settings.max_upload_mb,
            "gpu_enabled": settings.enable_gpu,
            "auth_enabled": settings.auth_enabled,
            "storage_dir": str(settings.storage_dir),
            "database": settings.database_url.split(":", 1)[0],
        }

    @app.post("/api/auth/login")
    def login(payload: LoginRequest, response: Response, settings: Settings = Depends(get_settings)) -> dict[str, object]:
        if not settings.admin_password:
            return {"authenticated": True, "auth_enabled": settings.auth_enabled}
        if payload.password != settings.admin_password:
            raise HTTPException(status_code=401, detail="Invalid password.")
        create_session_cookie(response, settings)
        return {"authenticated": True, "auth_enabled": True}

    @app.post("/api/auth/logout")
    def logout(response: Response) -> dict[str, bool]:
        clear_session_cookie(response)
        return {"ok": True}

    @app.get("/api/auth/me")
    def me(_: None = Depends(require_auth), settings: Settings = Depends(get_settings)) -> dict[str, object]:
        return {"authenticated": True, "auth_enabled": settings.auth_enabled}

    @app.post("/api/documents", dependencies=[Depends(require_auth)])
    async def upload_document(
        background_tasks: BackgroundTasks,
        file: UploadFile = File(...),
        processor_profile: str | None = Form(default=None),
        session: Session = Depends(get_session),
    ) -> dict[str, str]:
        settings = get_settings()
        data = await file.read(settings.max_upload_bytes + 1)
        service = DocumentService(session)
        try:
            document, job = service.create_document(file.filename or "document", data, processor_profile)
        except UploadValidationError as exc:
            raise HTTPException(status_code=400, detail={"code": exc.code, "message": exc.message}) from exc
        background_tasks.add_task(_process_job_task, job.id)
        return {"document_id": document.id, "job_id": job.id, "status": document.status}

    @app.get("/api/documents", dependencies=[Depends(require_auth)])
    def list_documents(
        status: str | None = None,
        q: str | None = None,
        limit: int = 50,
        offset: int = 0,
        session: Session = Depends(get_session),
    ) -> dict[str, object]:
        service = DocumentService(session)
        items = []
        for document in service.list_documents(status=status, q=q, limit=min(limit, 100), offset=offset):
            latest = service.latest_job(document.id)
            items.append(_document_response(document, latest))
        return {"items": items, "limit": limit, "offset": offset}

    @app.get("/api/documents/{document_id}", dependencies=[Depends(require_auth)])
    def get_document(document_id: str, session: Session = Depends(get_session)) -> dict[str, object]:
        service = DocumentService(session)
        try:
            document = service.get_document(document_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Document not found.") from exc
        return _document_response(document, service.latest_job(document.id))

    @app.delete("/api/documents/{document_id}", dependencies=[Depends(require_auth)])
    def delete_document(document_id: str, session: Session = Depends(get_session)) -> dict[str, bool]:
        service = DocumentService(session)
        try:
            service.delete_document(document_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Document not found.") from exc
        return {"ok": True}

    @app.get("/api/jobs/{job_id}", dependencies=[Depends(require_auth)])
    def get_job(job_id: str, session: Session = Depends(get_session)) -> dict[str, object]:
        service = DocumentService(session)
        try:
            job = service.get_job(job_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Job not found.") from exc
        return _job_response(job)

    @app.post("/api/documents/{document_id}/reprocess", dependencies=[Depends(require_auth)])
    def reprocess_document(
        document_id: str,
        payload: ReprocessRequest,
        background_tasks: BackgroundTasks,
        session: Session = Depends(get_session),
    ) -> dict[str, str]:
        service = DocumentService(session)
        try:
            job = service.create_reprocess_job(document_id, payload.processor_profile)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Document not found.") from exc
        background_tasks.add_task(_process_job_task, job.id)
        return {"document_id": document_id, "job_id": job.id, "status": "queued"}

    @app.get("/api/documents/{document_id}/pages", dependencies=[Depends(require_auth)])
    def pages(document_id: str, session: Session = Depends(get_session)) -> dict[str, object]:
        rows = session.query(Page).filter(Page.document_id == document_id).order_by(Page.page_number).all()
        return {"items": [_page_response(row) for row in rows]}

    @app.get("/api/documents/{document_id}/pages/{page_number}/image", dependencies=[Depends(require_auth)])
    def page_image(document_id: str, page_number: int, session: Session = Depends(get_session)) -> FileResponse:
        row = (
            session.query(Page)
            .filter(Page.document_id == document_id, Page.page_number == page_number)
            .first()
        )
        if row is None or not row.image_path:
            raise HTTPException(status_code=404, detail="Page image not found.")
        try:
            path = DocumentStorage().resolve_relative_path(document_id, row.image_path)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail="Page image not found.") from exc
        if not path.exists():
            raise HTTPException(status_code=404, detail="Page image not found.")
        return FileResponse(path, media_type="image/png")

    @app.get("/api/documents/{document_id}/elements", dependencies=[Depends(require_auth)])
    def elements(document_id: str, session: Session = Depends(get_session)) -> dict[str, object]:
        rows = session.query(Element).filter(Element.document_id == document_id).order_by(Element.page_number, Element.reading_order).all()
        return {"items": [_element_response(row) for row in rows]}

    @app.get("/api/documents/{document_id}/chunks", dependencies=[Depends(require_auth)])
    def chunks(document_id: str, session: Session = Depends(get_session)) -> dict[str, object]:
        rows = session.query(Chunk).filter(Chunk.document_id == document_id).order_by(Chunk.ordinal).all()
        return {"items": [_chunk_response(row) for row in rows]}

    @app.get("/api/documents/{document_id}/export", dependencies=[Depends(require_auth)])
    def export(document_id: str, format: str = "json") -> Response:
        storage = DocumentStorage()
        names = {"json": "document.json", "markdown": "document.md", "chunks": "chunks.jsonl"}
        if format == "zip":
            data = storage.build_zip(document_id)
            return StreamingResponse(
                iter([data]),
                media_type="application/zip",
                headers={"Content-Disposition": f'attachment; filename="{document_id}.zip"'},
            )
        if format not in names:
            raise HTTPException(status_code=400, detail="Unsupported export format.")
        path = storage.artifacts_dir(document_id) / names[format]
        if not path.exists():
            raise HTTPException(status_code=404, detail="Artifact not found.")
        return FileResponse(path)

    web_dist = _web_dist_dir()
    if web_dist.exists():
        assets_dir = web_dist / "assets"
        if assets_dir.exists():
            app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

        @app.get("/{full_path:path}", include_in_schema=False)
        def frontend(full_path: str) -> FileResponse:
            target = web_dist / full_path
            if full_path and target.exists() and target.is_file():
                return FileResponse(target)
            return FileResponse(web_dist / "index.html")

    return app


def _web_dist_dir() -> Path:
    return Path(__file__).resolve().parents[2] / "web" / "dist"


def _process_job_task(job_id: str) -> None:
    from multidoc.db import SessionLocal, init_db

    init_db()
    with SessionLocal() as session:
        try:
            DocumentService(session).process_job(job_id)
        except Exception:
            logger.exception("Background processing failed for job %s", job_id)


def _document_response(document: Document, latest_job) -> dict[str, object]:
    return {
        "id": document.id,
        "original_filename": document.original_filename,
        "mime_type": document.mime_type,
        "size_bytes": document.size_bytes,
        "sha256": document.sha256,
        "status": document.status,
        "page_count": document.page_count,
        "processor_profile": document.processor_profile,
        "created_at": document.created_at.isoformat() if document.created_at else None,
        "updated_at": document.updated_at.isoformat() if document.updated_at else None,
        "completed_at": document.completed_at.isoformat() if document.completed_at else None,
        "error_code": document.error_code,
        "error_message": document.error_message,
        "latest_job": _job_response(latest_job) if latest_job else None,
    }


def _job_response(job) -> dict[str, object]:
    return {
        "id": job.id,
        "document_id": job.document_id,
        "status": job.status,
        "progress_percent": job.progress_percent,
        "current_step": job.current_step,
        "started_at": job.started_at.isoformat() if job.started_at else None,
        "completed_at": job.completed_at.isoformat() if job.completed_at else None,
        "error_code": job.error_code,
        "error_message": job.error_message,
        "warnings": job.warnings_json or [],
        "timings": job.timings_json or {},
    }


def _page_response(page: Page) -> dict[str, object]:
    return {
        "page_number": page.page_number,
        "width": page.width,
        "height": page.height,
        "text": page.text,
        "markdown": page.markdown,
        "image_path": page.image_path,
        "image_url": f"/api/documents/{page.document_id}/pages/{page.page_number}/image"
        if page.image_path
        else None,
        "metadata": page.metadata_json,
    }


def _element_response(element: Element) -> dict[str, object]:
    return {
        "id": element.id,
        "page_number": element.page_number,
        "reading_order": element.reading_order,
        "type": element.type,
        "bbox": element.bbox_json,
        "text": element.text,
        "markdown": element.markdown,
        "html": element.html,
        "language": element.language,
        "confidence": element.confidence,
        "source_adapter": element.source_adapter,
        "metadata": element.metadata_json,
    }


def _chunk_response(chunk: Chunk) -> dict[str, object]:
    return {
        "id": chunk.id,
        "ordinal": chunk.ordinal,
        "text": chunk.text,
        "markdown": chunk.markdown,
        "page_start": chunk.page_start,
        "page_end": chunk.page_end,
        "element_ids": chunk.element_ids_json,
        "token_estimate": chunk.token_estimate,
        "metadata": chunk.metadata_json,
    }


app = create_app()
