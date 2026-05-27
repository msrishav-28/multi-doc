# Contributing

Thanks for helping improve Multidoc.

## Development Setup

```bash
python -m pip install -e .[dev]
cp .env.example .env
multidoc init-db
```

Frontend:

```bash
cd web
npm install
npm run dev
```

Backend:

```bash
multidoc serve --reload
```

## Quality Checks

Run before opening a pull request:

```bash
python -m pytest
python -m ruff check multidoc tests main.py document_intelligence.py evaluation.py alembic
python -m compileall multidoc tests main.py document_intelligence.py evaluation.py alembic
cd web
npm run build
```

## Contribution Guidelines

- Keep the default install lightweight and CPU-safe.
- Do not add heavyweight ML dependencies to the base dependency set.
- Do not return fake OCR, fake table extraction, or guessed image descriptions.
- Preserve stable API response shapes unless a migration plan is included.
- Add tests for upload validation, auth boundaries, processing behavior, and exports when changing those paths.
- Keep generated uploads, databases, logs, model files, and build outputs out of Git.

## Adapter Contributions

Adapter work should include:

- Availability detection that does not load large models at import time.
- Clear failure errors when runtime configuration is incomplete.
- At least one smoke fixture.
- Warnings for fallback behavior or uncertain extraction.
- Documentation updates in `docs/PROCESSORS.md`.

## Commit Style

Use concise, descriptive commit messages. Keep unrelated changes in separate commits when practical.
