from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class DocumentStatus(StrEnum):
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELED = "canceled"


class JobStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELED = "canceled"


class ElementType(StrEnum):
    TITLE = "title"
    HEADING = "heading"
    PARAGRAPH = "paragraph"
    LIST = "list"
    TABLE = "table"
    FIGURE = "figure"
    IMAGE = "image"
    FORMULA = "formula"
    CHART = "chart"
    FOOTNOTE = "footnote"
    HEADER = "header"
    FOOTER = "footer"
    UNKNOWN = "unknown"


class BoundingBox(BaseModel):
    x: float
    y: float
    width: float
    height: float
    unit: str = "pixel"


class DocumentSummary(BaseModel):
    id: str
    filename: str
    mime_type: str
    page_count: int = 0
    status: DocumentStatus
    processor_profile: str
    created_at: datetime | None = None
    completed_at: datetime | None = None
    error_code: str | None = None
    error_message: str | None = None


class PageResult(BaseModel):
    page_number: int
    width: float | None = None
    height: float | None = None
    text: str = ""
    markdown: str = ""
    image_path: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class ElementResult(BaseModel):
    id: str
    page_number: int
    reading_order: int
    type: ElementType
    bbox: BoundingBox | None = None
    text: str = ""
    markdown: str = ""
    html: str | None = None
    language: str | None = None
    confidence: float | None = None
    source_adapter: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class ChunkResult(BaseModel):
    id: str
    ordinal: int
    text: str
    markdown: str
    page_start: int
    page_end: int
    element_ids: list[str] = Field(default_factory=list)
    token_estimate: int = 0
    metadata: dict[str, Any] = Field(default_factory=dict)


class CanonicalDocument(BaseModel):
    document: DocumentSummary
    pages: list[PageResult] = Field(default_factory=list)
    elements: list[ElementResult] = Field(default_factory=list)
    chunks: list[ChunkResult] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
