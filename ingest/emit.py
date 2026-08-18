"""Emit build artifacts: corpus.jsonl, embeddings.npy, manifest.json (design §6.5)."""

from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path
from typing import Any

from app.loader import (
    CORPUS_FILENAME,
    EMBEDDINGS_FILENAME,
    EXPECTED_EMBEDDING_DIM,
    EXPECTED_EMBEDDING_MODEL_ID,
    MANIFEST_FILENAME,
)
from ingest.embed import embed_chunks


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_corpus_jsonl(chunks: list[dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for chunk in chunks:
            handle.write(json.dumps(chunk, ensure_ascii=False) + "\n")


def emit_build(
    chunks: list[dict[str, Any]],
    build_dir: Path,
    *,
    sources: list[dict[str, Any]] | None = None,
    model_revision: str = "Xenova/bge-small-en-v1.5-onnx",
    notes: str | None = None,
) -> dict[str, Any]:
    """Write corpus + embeddings + manifest; return the manifest dict."""
    build_dir.mkdir(parents=True, exist_ok=True)
    corpus_path = build_dir / CORPUS_FILENAME
    embeddings_path = build_dir / EMBEDDINGS_FILENAME
    manifest_path = build_dir / MANIFEST_FILENAME

    write_corpus_jsonl(chunks, corpus_path)
    vectors = embed_chunks(chunks, embeddings_path)
    if vectors.shape != (len(chunks), EXPECTED_EMBEDDING_DIM):
        raise RuntimeError(
            f"Embedding shape {vectors.shape} != {(len(chunks), EXPECTED_EMBEDDING_DIM)}"
        )

    manifest: dict[str, Any] = {
        "build_date": date.today().isoformat(),
        "chunk_count": len(chunks),
        "embedding_model": {
            "id": EXPECTED_EMBEDDING_MODEL_ID,
            "revision": model_revision,
            "dimensions": EXPECTED_EMBEDDING_DIM,
        },
        "sources": sources or [],
        "artifact_hashes": {
            CORPUS_FILENAME: _sha256_file(corpus_path),
            EMBEDDINGS_FILENAME: _sha256_file(embeddings_path),
        },
        "notes": notes,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest
