# API Reference

Base URL for local development:

```text
http://127.0.0.1:8000
```

If `MULTIDOC_API_KEYS` is set, pass an API key with:

```text
X-API-Key: your-key
```

If auth is disabled, API calls do not require credentials. Do not expose auth-disabled deployments outside trusted local development.

## Health

```http
GET /api/health
```

Example response:

```json
{
  "status": "ok",
  "version": "0.1.0",
  "storage": "ok"
}
```

## Capabilities

```http
GET /api/capabilities
```

Returns installed processors, supported profiles, file types, upload limit, auth mode, storage path, and database type.

## Authentication

```http
POST /api/auth/login
Content-Type: application/json

{"password": "admin-password"}
```

Creates an HTTP-only `multidoc_session` cookie when `MULTIDOC_ADMIN_PASSWORD` is configured.

```http
POST /api/auth/logout
```

Clears the session cookie.

```http
GET /api/auth/me
```

Returns the current auth state.

## Upload Document

```http
POST /api/documents
Content-Type: multipart/form-data
```

Fields:

- `file`: PDF, PNG, JPG, JPEG, TIF, or TIFF.
- `processor_profile`: optional, one of `basic`, `balanced`, `ocr-heavy`, or `markdown-heavy`.

Example:

```bash
curl -X POST http://127.0.0.1:8000/api/documents \
  -H "X-API-Key: dev-key" \
  -F "file=@sample.pdf" \
  -F "processor_profile=balanced"
```

Example response:

```json
{
  "document_id": "doc_...",
  "job_id": "job_...",
  "status": "queued"
}
```

## List Documents

```http
GET /api/documents?status=completed&q=invoice&limit=50&offset=0
```

Filters:

- `status`: optional document status.
- `q`: optional filename search.
- `limit`: default 50, capped at 100.
- `offset`: default 0.

## Get Document

```http
GET /api/documents/{document_id}
```

Returns document metadata and the latest job status.

## Delete Document

```http
DELETE /api/documents/{document_id}
```

Deletes database rows and stored artifacts for the document.

## Job Status

```http
GET /api/jobs/{job_id}
```

Returns job status, progress, current step, warnings, timings, and errors.

## Reprocess

```http
POST /api/documents/{document_id}/reprocess
Content-Type: application/json

{"processor_profile": "basic"}
```

Creates a new job for an existing original file.

## Pages

```http
GET /api/documents/{document_id}/pages
```

Each page includes text, Markdown, dimensions, metadata, and `image_url` when a preview exists.

## Page Preview Image

```http
GET /api/documents/{document_id}/pages/{page_number}/image
```

Returns the generated page preview PNG when available.

## Elements

```http
GET /api/documents/{document_id}/elements
```

Returns structured text/layout elements ordered by page and reading order.

## Chunks

```http
GET /api/documents/{document_id}/chunks
```

Returns RAG-ready chunks with page range, element IDs, and token estimate.

## Export

```http
GET /api/documents/{document_id}/export?format=json
GET /api/documents/{document_id}/export?format=markdown
GET /api/documents/{document_id}/export?format=chunks
GET /api/documents/{document_id}/export?format=zip
```

Formats:

- `json`: canonical `document.json`.
- `markdown`: normalized `document.md`.
- `chunks`: JSONL `chunks.jsonl`.
- `zip`: bundle containing `document.json`, `document.md`, `chunks.jsonl`, and `metadata.json`.

## Error Shape

FastAPI returns standard HTTP errors. Upload validation errors use stable codes in `detail`:

```json
{
  "detail": {
    "code": "unsupported_mime_type",
    "message": "The file content does not match a supported document type."
  }
}
```
