# Configuration

Multidoc reads settings from environment variables with the `MULTIDOC_` prefix. A local `.env` file is supported.

Start from:

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `MULTIDOC_DATABASE_URL` | `sqlite:///data/multidoc.db` | SQLAlchemy database URL. SQLite is the beta default. Postgres URLs are supported by SQLAlchemy when the proper driver is installed. |
| `MULTIDOC_STORAGE_DIR` | `data/storage` | Filesystem root for originals, page previews, and artifacts. |
| `MULTIDOC_MAX_UPLOAD_MB` | `100` | Maximum upload size in megabytes. |
| `MULTIDOC_ADMIN_PASSWORD` | empty | Enables web password login when set. |
| `MULTIDOC_API_KEYS` | empty | Comma-separated API keys accepted through `X-API-Key`. |
| `MULTIDOC_DEFAULT_PROCESSOR` | `balanced` | Default profile used when upload does not specify one. |
| `MULTIDOC_ENABLE_GPU` | `false` | Capability flag for GPU-aware deployments. The built-in beta path does not require GPU. |
| `MULTIDOC_LOG_LEVEL` | `info` | Reserved logging level setting. |
| `MULTIDOC_SESSION_SECRET` | local dev secret | Signing secret for web session cookies. Change before production-like deployment. |
| `MULTIDOC_SECURE_COOKIES` | `false` | Set to `true` when serving over HTTPS. |
| `MULTIDOC_PROCESSING_TIMEOUT_SECONDS` | `900` | Processing timeout budget reserved for worker/runtime enforcement. |

## Auth Modes

Development mode:

```text
MULTIDOC_ADMIN_PASSWORD=
MULTIDOC_API_KEYS=
```

Auth is disabled. Use only on trusted local machines.

Single-workspace web login:

```text
MULTIDOC_ADMIN_PASSWORD=strong-password
MULTIDOC_SESSION_SECRET=long-random-secret
MULTIDOC_SECURE_COOKIES=true
```

API key mode:

```text
MULTIDOC_API_KEYS=key-one,key-two
```

Both web session auth and API key auth can be enabled together.

## Storage Layout

Default storage:

```text
data/storage/{document_id}/
  original/{safe_filename}
  artifacts/document.json
  artifacts/document.md
  artifacts/chunks.jsonl
  artifacts/metadata.json
  pages/page_0001.png
```

Runtime storage and databases are ignored by Git.
