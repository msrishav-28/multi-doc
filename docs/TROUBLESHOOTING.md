# Troubleshooting

## `python` Is Not Found

Install Python 3.11 or use the Python launcher on Windows:

```powershell
py -3.11 -m pip install -e .[dev]
py -3.11 -m pytest
```

## Web App Shows API Errors

Confirm the backend is running:

```bash
curl http://127.0.0.1:8000/api/health
```

If using Vite dev server, keep the backend on `http://127.0.0.1:8000`.

## `/documents` 404s On Port 8000

Build the frontend first:

```bash
cd web
npm run build
cd ..
multidoc serve
```

FastAPI serves the React app only when `web/dist` exists.

## Upload Rejected

Supported file types:

- PDF
- PNG
- JPG/JPEG
- TIFF/TIF

The app checks both filename extension and file signature. A renamed file with the wrong extension will be rejected.

## Uploaded PDF Has Preview But No Text

The PDF is likely scanned or image-only. The built-in `basic` adapter does not OCR. Install and validate an OCR adapter before expecting scanned text extraction.

## `balanced` Falls Back To `basic`

Docling is not installed. Install it with:

```bash
python -m pip install -e .[docling]
```

Then restart the API.

## Login Is Not Required

Auth is disabled when both `MULTIDOC_ADMIN_PASSWORD` and `MULTIDOC_API_KEYS` are empty. Set one or both before exposing the service beyond local development.

## Docker Build Fails During npm Install

Remove local frontend dependencies and retry:

```bash
cd web
rm -rf node_modules
cd ..
docker compose build --no-cache
```

On Windows PowerShell:

```powershell
Remove-Item -Recurse -Force web\node_modules
docker compose build --no-cache
```

## Database Or Storage Permission Error

Make sure the configured database directory and storage directory exist and are writable by the process.

For Docker, verify that `./data` can be mounted and written.
