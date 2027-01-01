"""Read the corpus into Postgres. Safe to rerun: each document is replaced whole."""

import argparse
import sys
from pathlib import Path

import yaml
from pypdf import PdfReader

from reglens.chunking import chunk_document
from reglens.config import get_settings
from reglens.embeddings import embed_passages
from reglens.models import Document
from reglens.store import Store, create_schema


def load_manifest(path: Path) -> list[Document]:
    data = yaml.safe_load(path.read_text())
    return [Document.model_validate(d) for d in data["documents"]]


def read_pages(path: Path) -> list[str]:
    if path.suffix == ".pdf":
        return [page.extract_text() or "" for page in PdfReader(path).pages]
    return [path.read_text()]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path("corpus/manifest.yaml"))
    parser.add_argument("--dry-run", action="store_true", help="split only; no database")
    args = parser.parse_args()
    url = get_settings().database_url.get_secret_value()
    store = None
    if not args.dry_run:
        create_schema(url)
        store = Store(url)
    missing = 0
    try:
        for doc in load_manifest(args.manifest):
            path = args.manifest.parent / doc.file
            if not path.exists():
                print(f"MISSING  {doc.id}: {path}")
                missing += 1
                continue
            chunks = chunk_document(doc, read_pages(path))
            if not chunks:
                raise SystemExit(f"{doc.id}: no text found; refusing to load an empty document")
            if store:
                texts = [f"{c.doc_title} {c.heading}\n{c.content}" for c in chunks]
                store.replace_document(doc.id, chunks, embed_passages(texts))
            print(f"OK       {doc.id}: {len(chunks)} chunks, last is {chunks[-1].clause}")
    finally:
        if store:
            store.close()
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
