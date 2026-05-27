# Multidoc

Multidoc is a self-hosted document intelligence product for RAG and knowledge teams. It ingests PDFs and images, processes them through pluggable document parsing/OCR adapters, and exports clean Markdown, canonical JSON, and retrieval-ready JSONL chunks.

The default install is intentionally lightweight and CPU-safe. Heavy model integrations such as Docling, PaddleOCR, Surya, and Marker are optional extras.

## Product Scope

Multidoc is built for teams that need to convert local documents into reviewable, structured artifacts for retrieval pipelines. The beta focuses on:

- PDF/image upload and validation.
- Page previews for visual review.
- Digital PDF text extraction.
- Canonical JSON, Markdown, and JSONL chunk exports.
- Single-workspace self-hosted operation.

The beta does not claim production OCR quality for scanned documents unless an optional OCR adapter is installed and validated.

## Quick Start

```bash
python -m pip install -e .[dev]
cp .env.example .env
multidoc init-db
multidoc serve --reload
```

The API starts at `http://127.0.0.1:8000`.

For frontend development:

```bash
cd web
npm install
npm run dev
```

For a single-port beta build:

```bash
cd web
npm run build
cd ..
multidoc serve
```

Then open `http://127.0.0.1:8000/documents`.

On Windows PowerShell, use `Copy-Item .env.example .env` instead of `cp .env.example .env`.

## Environment

```text
MULTIDOC_DATABASE_URL=sqlite:///data/multidoc.db
MULTIDOC_STORAGE_DIR=data/storage
MULTIDOC_MAX_UPLOAD_MB=100
MULTIDOC_ADMIN_PASSWORD=
MULTIDOC_API_KEYS=
MULTIDOC_DEFAULT_PROCESSOR=balanced
MULTIDOC_ENABLE_GPU=false
MULTIDOC_LOG_LEVEL=info
MULTIDOC_SESSION_SECRET=change-me-before-production
MULTIDOC_SECURE_COOKIES=false
MULTIDOC_PROCESSING_TIMEOUT_SECONDS=900
```

If `MULTIDOC_ADMIN_PASSWORD` and `MULTIDOC_API_KEYS` are unset, the app runs in local development mode with auth disabled.

## Documentation

- [Docs index](docs/README.md)
- [Installation and local development](docs/INSTALLATION.md)
- [API reference](docs/API.md)
- [Configuration](docs/CONFIGURATION.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Deployment](docs/DEPLOYMENT.md)
- [Processor adapters](docs/PROCESSORS.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)
- [Beta release checklist](docs/BETA_RELEASE.md)
- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)

## Processor Profiles

- `basic`: always available; extracts digital PDF text blocks, page previews, image previews, Markdown, and chunks without OCR.
- `balanced`: uses Docling when installed, otherwise falls back to `basic` with a warning.
- `ocr-heavy`: reserved for PaddleOCR/Surya installations; falls back cleanly if unavailable.
- `markdown-heavy`: uses Marker when installed, otherwise falls back to `basic`.

## Beta Readiness

This beta is useful for self-hosted testing with born-digital PDFs and image cataloging. It is not yet a finished OCR product.

Ready in beta:

- Upload, process, review, delete, and export flows.
- Single-port FastAPI + React deployment after `npm run build`.
- Digital PDF page previews and text block extraction with bounding boxes.
- Markdown and JSONL chunk exports for RAG ingestion.
- API key/session-auth capable self-hosted mode.
- SQLite by default, Postgres-compatible database URL.

Still experimental:

- Scanned document OCR.
- Complex table/chart/formula extraction.
- Full Docling/PaddleOCR/Surya/Marker production mapping.
- Team accounts, billing, hosted multi-tenancy.

## API

- `GET /api/health`
- `GET /api/capabilities`
- `POST /api/documents`
- `GET /api/documents`
- `GET /api/documents/{document_id}`
- `GET /api/jobs/{job_id}`
- `GET /api/documents/{document_id}/pages`
- `GET /api/documents/{document_id}/elements`
- `GET /api/documents/{document_id}/chunks`
- `GET /api/documents/{document_id}/export?format=json|markdown|chunks|zip`

## Security Posture

This v1 is designed for self-hosted single-workspace use. Uploads are validated by extension and file signature, stored under generated document IDs, and never served from arbitrary user-provided paths. API keys and password-protected web sessions can be enabled with environment variables.

## License

Apache-2.0. See [LICENSE](LICENSE).
