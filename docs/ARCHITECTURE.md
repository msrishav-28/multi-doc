# Architecture

Multidoc is organized as a Python backend/package plus a React web app.

```mermaid
flowchart LR
  Browser["React web app"] --> API["FastAPI API"]
  API --> Auth["Session/API key auth"]
  API --> Service["DocumentService"]
  Service --> DB["SQLAlchemy database"]
  Service --> Storage["Filesystem storage"]
  Service --> Registry["Processor registry"]
  Registry --> Basic["Basic adapter"]
  Registry --> Optional["Docling/PaddleOCR/Surya/Marker adapters"]
```

## Backend

Main package: `multidoc`

Important modules:

- `multidoc.api.app`: FastAPI application and route definitions.
- `multidoc.api.auth`: session cookie and API key checks.
- `multidoc.config`: environment-driven settings.
- `multidoc.db`: SQLAlchemy engine/session setup.
- `multidoc.models`: database models.
- `multidoc.schemas`: canonical output schemas.
- `multidoc.service`: document lifecycle, jobs, processing, persistence.
- `multidoc.storage`: original file and artifact storage.
- `multidoc.processing.registry`: processor profile resolution.
- `multidoc.adapters`: processing adapters.
- `multidoc.cli`: command line entry point.

Legacy entry points:

- `main.py`
- `document_intelligence.py`

These remain compatibility wrappers around the new package.

## Frontend

Web app directory: `web`

Stack:

- React
- Vite
- TypeScript
- Tailwind CSS
- TanStack Query
- Lucide icons

Routes:

- `/login`
- `/documents`
- `/documents/:id`
- `/settings`

The production FastAPI app serves `web/dist` when it exists.

## Data Model

Primary tables:

- `documents`
- `processing_jobs`
- `pages`
- `elements`
- `chunks`

The database stores metadata and structured results. The filesystem stores original uploads and export artifacts.

## Processing Flow

1. User uploads a document.
2. API validates extension, signature-sniffed MIME type, size, and filename.
3. Original file is stored under a generated document ID.
4. A processing job is created.
5. The worker resolves a processor profile.
6. Adapter returns a canonical document.
7. Pages, elements, chunks, and artifacts are persisted.
8. The review UI and export endpoints read persisted results.

## Adapter Boundary

Adapters are responsible for turning an input file into `CanonicalDocument`. They must not:

- Return fake content.
- Hide fatal failures as success.
- Download large models on import.
- Trust user-controlled model paths.

The built-in `basic` adapter is deterministic and always available.
