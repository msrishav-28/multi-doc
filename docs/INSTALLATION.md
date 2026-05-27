# Installation And Local Development

## Requirements

- Python 3.11 or newer.
- Node.js 20 or newer.
- npm.
- Git.

The default backend install is CPU-safe. Optional document intelligence engines are installed through Python extras.

## Backend Setup

```bash
git clone https://github.com/msrishav-28/multi-doc.git
cd multi-doc
python -m pip install --upgrade pip
python -m pip install -e .[dev]
cp .env.example .env
multidoc init-db
multidoc serve --reload
```

On Windows PowerShell:

```powershell
git clone https://github.com/msrishav-28/multi-doc.git
cd multi-doc
python -m pip install --upgrade pip
python -m pip install -e .[dev]
Copy-Item .env.example .env
multidoc init-db
multidoc serve --reload
```

The backend listens on `http://127.0.0.1:8000`.

## Frontend Development

Run Vite in a second terminal:

```bash
cd web
npm install
npm run dev
```

Open `http://127.0.0.1:5173/documents`.

The development frontend calls the API on `http://127.0.0.1:8000`.

## Single-Port Local Build

Build the web app and serve it from FastAPI:

```bash
cd web
npm run build
cd ..
multidoc serve
```

Open `http://127.0.0.1:8000/documents`.

## CLI Usage

Initialize the database:

```bash
multidoc init-db
```

Process one file:

```bash
multidoc process --input path/to/document.pdf --output output
```

Process a directory:

```bash
multidoc batch --input data/input --output output
```

Run the queued-job worker once:

```bash
multidoc worker --once
```

Run the API:

```bash
multidoc serve --host 127.0.0.1 --port 8000
```

## Validation

Run backend tests:

```bash
python -m pytest
```

Run lint:

```bash
python -m ruff check multidoc tests main.py document_intelligence.py evaluation.py alembic
```

Build frontend:

```bash
cd web
npm run build
```
