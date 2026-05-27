# Processor Adapters

Multidoc uses processor profiles to select an adapter at runtime.

## Profiles

| Profile | Current beta behavior |
| --- | --- |
| `basic` | Always available. Extracts digital PDF text blocks, page previews, image previews, Markdown, and chunks. Does not OCR scanned images. |
| `balanced` | Uses Docling when installed. Falls back to `basic` with a warning when Docling is unavailable. |
| `ocr-heavy` | Intended for PaddleOCR or Surya. Falls back to `basic` when OCR adapters are unavailable. |
| `markdown-heavy` | Intended for Marker. Falls back to `basic` when Marker is unavailable. |

## Basic Adapter

The built-in adapter supports:

- PDF page rendering.
- Digital PDF text extraction.
- PDF text block extraction with bounding boxes.
- PNG/JPG/TIFF image preview registration.
- Markdown generation.
- JSONL chunk generation.

It does not perform OCR. If a document is a scanned image-only PDF, the preview should render but extracted text may be empty.

## Optional Extras

Install optional dependencies only when you need them:

```bash
python -m pip install -e .[docling]
python -m pip install -e .[paddleocr]
python -m pip install -e .[surya]
python -m pip install -e .[marker]
```

Development install with an optional extra:

```bash
python -m pip install -e .[dev,docling]
```

## Capabilities Endpoint

Check installed adapters:

```bash
curl http://127.0.0.1:8000/api/capabilities
```

The response marks each adapter as `available: true` or `available: false`.

## Adapter Contract

Every adapter should expose:

- `name`
- `is_available()`
- `supported_mime_types`
- `capabilities`
- `process(input_path, options)`

Adapters must return `CanonicalDocument` and should preserve warnings when quality is uncertain.

## Beta Integration Status

Docling has a conservative integration path. PaddleOCR, Surya, and Marker availability is detected, but production runtime wiring is intentionally guarded until each adapter is validated with fixtures and failure-mode tests.

This keeps the default install reliable and prevents heavyweight ML dependencies from breaking startup.
