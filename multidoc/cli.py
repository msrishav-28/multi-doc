from __future__ import annotations

import argparse
import json
from pathlib import Path

import uvicorn

from multidoc.config import get_settings
from multidoc.db import SessionLocal, init_db
from multidoc.service import DocumentService
from multidoc.storage import DocumentStorage


def process_file(input_path: Path, output_dir: Path, processor_profile: str | None = None) -> str:
    init_db()
    data = input_path.read_bytes()
    with SessionLocal() as session:
        service = DocumentService(session)
        document, job = service.create_document(input_path.name, data, processor_profile)
        service.process_job(job.id)
        output_dir.mkdir(parents=True, exist_ok=True)
        artifact = DocumentStorage().read_artifact(document.id, "document.json")
        output_path = output_dir / f"{input_path.stem}.json"
        output_path.write_bytes(artifact)
        return document.id


def run_worker(once: bool = False) -> None:
    init_db()
    while True:
        with SessionLocal() as session:
            processed = DocumentService(session).process_next_queued_job()
        if once or processed is None:
            break


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Multidoc document intelligence")
    subparsers = parser.add_subparsers(dest="command")

    serve = subparsers.add_parser("serve", help="Run the API server")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    serve.add_argument("--reload", action="store_true")

    process = subparsers.add_parser("process", help="Process one document")
    process.add_argument("--input", required=True)
    process.add_argument("--output", default="output")
    process.add_argument("--processor", default=None)

    batch = subparsers.add_parser("batch", help="Process a directory of documents")
    batch.add_argument("--input", required=True)
    batch.add_argument("--output", default="output")
    batch.add_argument("--processor", default=None)

    worker = subparsers.add_parser("worker", help="Process queued jobs")
    worker.add_argument("--once", action="store_true")

    subparsers.add_parser("init-db", help="Initialize database tables")

    args, unknown = parser.parse_known_args(argv)

    # Compatibility with the original prototype CLI.
    if args.command is None and "--mode" in (argv or []):
        legacy = _parse_legacy_args(argv or [])
        if legacy["mode"] == "batch":
            _batch(Path(legacy["input"]), Path(legacy["output"]), legacy.get("processor"))
            return
        process_file(Path(legacy["input"]), Path(legacy["output"]), legacy.get("processor"))
        return

    if args.command == "serve":
        uvicorn.run("multidoc.api.app:app", host=args.host, port=args.port, reload=args.reload)
    elif args.command == "process":
        document_id = process_file(Path(args.input), Path(args.output), args.processor)
        print(json.dumps({"document_id": document_id}, indent=2))
    elif args.command == "batch":
        _batch(Path(args.input), Path(args.output), args.processor)
    elif args.command == "worker":
        run_worker(once=args.once)
    elif args.command == "init-db":
        init_db()
        print(f"Initialized database at {get_settings().database_url}")
    else:
        parser.print_help()


def _batch(input_dir: Path, output_dir: Path, processor_profile: str | None) -> None:
    paths = [
        path
        for path in sorted(input_dir.iterdir())
        if path.suffix.lower() in {".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff"}
    ]
    for path in paths:
        process_file(path, output_dir, processor_profile)
    print(json.dumps({"processed": len(paths)}, indent=2))


def _parse_legacy_args(argv: list[str]) -> dict[str, str]:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--mode", default="single")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", default="output")
    parser.add_argument("--processor", default=None)
    parser.add_argument("--gpu", default=None)
    parser.add_argument("--batch_size", default=None)
    parser.add_argument("--optimize", action="store_true")
    parsed = parser.parse_args(argv)
    return vars(parsed)


if __name__ == "__main__":
    main()
