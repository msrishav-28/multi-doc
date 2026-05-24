# Multidoc Beta Release Checklist

## Releaseable Beta Criteria

- `python -m pip install -e .[dev]` succeeds.
- `npm install` succeeds in `web/`.
- `npm run build` succeeds in `web/`.
- `multidoc init-db` initializes the database.
- `multidoc serve` serves both `/api/*` and the React app after the frontend build exists.
- Uploading a born-digital PDF creates:
  - `document.json`
  - `document.md`
  - `chunks.jsonl`
  - `metadata.json`
  - page preview PNGs
- `/api/capabilities` clearly marks optional processors as available or not installed.
- `MULTIDOC_ADMIN_PASSWORD` or `MULTIDOC_API_KEYS` is set before exposing the app beyond localhost.

## Known Beta Limits

- The built-in `basic` processor does not OCR scanned images.
- OCR-heavy profiles require optional adapter installation and validation.
- Docling integration is intentionally conservative until real document mapping is expanded.
- Docker must be validated on a machine with Docker installed.

## Recommended Beta Demo

Use a born-digital PDF containing headings and paragraphs. The beta should show page previews, extracted block text, Markdown, elements, and chunks.
