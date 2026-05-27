# Deployment

Multidoc beta is designed for self-hosted single-workspace deployments.

## Local Production-Style Run

Build the frontend:

```bash
cd web
npm ci
npm run build
cd ..
```

Configure auth:

```bash
cp .env.example .env
```

Set at least:

```text
MULTIDOC_ADMIN_PASSWORD=strong-password
MULTIDOC_API_KEYS=long-random-api-key
MULTIDOC_SESSION_SECRET=long-random-session-secret
```

Initialize and run:

```bash
multidoc init-db
multidoc serve --host 0.0.0.0 --port 8000
```

Open:

```text
http://127.0.0.1:8000/documents
```

## Docker

Build and run:

```bash
docker compose up --build
```

The container serves the API and web app on port `8000`.

Persistent data is mounted from `./data` to `/data`.

## Docker Environment

`docker-compose.yml` sets:

```text
MULTIDOC_DATABASE_URL=sqlite:////data/multidoc.db
MULTIDOC_STORAGE_DIR=/data/storage
MULTIDOC_MAX_UPLOAD_MB=100
MULTIDOC_DEFAULT_PROCESSOR=balanced
```

Before exposing Docker beyond localhost, add:

```yaml
environment:
  MULTIDOC_ADMIN_PASSWORD: "strong-password"
  MULTIDOC_API_KEYS: "long-random-api-key"
  MULTIDOC_SESSION_SECRET: "long-random-session-secret"
  MULTIDOC_SECURE_COOKIES: "true"
```

Use `MULTIDOC_SECURE_COOKIES=true` only behind HTTPS.

## Healthcheck

```http
GET /api/health
```

Docker also includes a healthcheck against this endpoint.

## Reverse Proxy Notes

When placing Multidoc behind a reverse proxy:

- Terminate HTTPS at the proxy.
- Set `MULTIDOC_SECURE_COOKIES=true`.
- Keep storage outside the static web root.
- Limit request body size to match `MULTIDOC_MAX_UPLOAD_MB`.
- Do not expose the app without password or API key auth.

## Database

SQLite is the beta default and is sufficient for a single-workspace deployment.

Postgres can be used through `MULTIDOC_DATABASE_URL` if the correct SQLAlchemy driver is installed. For example, install `psycopg` and set a Postgres URL.

## Backups

Back up:

- The database file or managed database.
- `MULTIDOC_STORAGE_DIR`.
- The `.env` file or secret manager values.

Artifacts can be regenerated only if the original files are preserved.
