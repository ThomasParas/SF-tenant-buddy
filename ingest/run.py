"""Ingestion entrypoint: build committed offline artifacts (design §5–§6).

Default mode uses the curated seed corpus so the query app can demo offline
without depending on AmLegal scrape success (design §12). Pass --fetch to attempt
live downloads into data/raw/ (may fail on blocked hosts).
"""

from __future__ import annotations

import argparse
from pathlib import Path

from ingest.download_model import download_model
from ingest.emit import emit_build
from ingest.seed_corpus import build_seed_chunks

ROOT = Path(__file__).resolve().parent.parent
BUILD_DIR = ROOT / "data" / "build"
RAW_DIR = ROOT / "data" / "raw"
SOURCES = Path(__file__).resolve().parent / "sources.yaml"


def run_seed() -> None:
    download_model()
    chunks = build_seed_chunks()
    sources = [
        {
            "id": "seed-sf-ca-housing",
            "name": "Seed corpus — SF Admin Code Ch. 37 highlights, AB 1482, Ellis, Rent Board guides",
            "authority": "mixed",
            "url": "see per-chunk url fields",
            "sha256": "seed",
            "fetched": chunks[0]["source_fetched"] if chunks else "",
        }
    ]
    manifest = emit_build(
        chunks,
        BUILD_DIR,
        sources=sources,
        notes=(
            "Seed corpus for demo/handoff. Replace by expanding ingest once design "
            "§12 fetch/parse questions are resolved. Passages are normalized excerpts "
            "tied to official URLs; re-verify against primary sources when refreshing."
        ),
    )
    print(
        f"Wrote {manifest['chunk_count']} chunks to {BUILD_DIR} "
        f"(build_date={manifest['build_date']})"
    )


def run_fetch() -> None:
    from ingest.chunk import chunk_document
    from ingest.fetch import fetch_sources
    from ingest.parse import parse_raw

    download_model()
    records = fetch_sources(SOURCES, RAW_DIR)
    chunks = []
    for record in records:
        raw_path = RAW_DIR / record["path"]
        parsed = parse_raw(raw_path)
        chunks.extend(chunk_document(parsed, source=record))
    if not chunks:
        raise SystemExit("Fetch produced no chunks; falling back is recommended: omit --fetch")
    manifest = emit_build(chunks, BUILD_DIR, sources=records)
    print(
        f"Wrote {manifest['chunk_count']} chunks from fetch to {BUILD_DIR} "
        f"(build_date={manifest['build_date']})"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Build SF Tenant Buddy corpus artifacts")
    parser.add_argument(
        "--fetch",
        action="store_true",
        help="Attempt live source fetch/parse (may fail if sites block automation)",
    )
    args = parser.parse_args()
    if args.fetch:
        run_fetch()
    else:
        run_seed()


if __name__ == "__main__":
    main()
