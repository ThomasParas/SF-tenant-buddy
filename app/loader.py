"""Load and validate committed build artifacts at query-app startup (design §7.1, §6.5).

No network. If the build directory is empty, returns an unloaded state so the UI can
run in not-built mode. If artifacts are present but invalid (model mismatch, row
count mismatch, bad hashes), raises CorpusLoadError — refuse to start.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
from rank_bm25 import BM25Okapi

from app.glossary import load_aliases

# Must match whatever ingest writes into manifest.json. Load-bearing: wrong model
# means stored vectors are meaningless and retrieval would silently return nonsense.
EXPECTED_EMBEDDING_MODEL_ID = "BAAI/bge-small-en-v1.5"
EXPECTED_EMBEDDING_DIM = 384

CORPUS_FILENAME = "corpus.jsonl"
EMBEDDINGS_FILENAME = "embeddings.npy"
MANIFEST_FILENAME = "manifest.json"

_TOKEN_RE = re.compile(r"[a-z0-9]+(?:'[a-z]+)?", re.IGNORECASE)


class CorpusLoadError(Exception):
    """Raised when build artifacts exist but fail validation."""


def tokenize(text: str) -> list[str]:
    """Simple alphanumeric tokenizer shared by BM25 indexing and query."""
    return [m.group(0).lower() for m in _TOKEN_RE.finditer(text or "")]


@dataclass
class CorpusState:
    """In-memory corpus + indexes for retrieval."""

    loaded: bool
    chunks: list[dict[str, Any]]
    embeddings: np.ndarray | None
    manifest: dict[str, Any] | None
    corpus_date: str
    build_dir: Path
    bm25: BM25Okapi | None = None
    aliases: list[dict[str, Any]] = field(default_factory=list)
    chunk_by_id: dict[str, dict[str, Any]] = field(default_factory=dict)
    coverage_labels: list[str] = field(default_factory=list)

    @classmethod
    def unloaded(cls, build_dir: Path) -> CorpusState:
        return cls(
            loaded=False,
            chunks=[],
            embeddings=None,
            manifest=None,
            corpus_date="not built yet",
            build_dir=build_dir,
            bm25=None,
            aliases=load_aliases(),
            chunk_by_id={},
            coverage_labels=[],
        )


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, start=1):
            stripped = line.strip()
            if not stripped:
                continue
            try:
                obj = json.loads(stripped)
            except json.JSONDecodeError as exc:
                raise CorpusLoadError(
                    f"{path.name} line {line_no}: invalid JSON ({exc})"
                ) from exc
            if not isinstance(obj, dict):
                raise CorpusLoadError(
                    f"{path.name} line {line_no}: expected a JSON object per line"
                )
            chunks.append(obj)
    return chunks


def _artifact_paths(build_dir: Path) -> dict[str, Path]:
    return {
        "corpus": build_dir / CORPUS_FILENAME,
        "embeddings": build_dir / EMBEDDINGS_FILENAME,
        "manifest": build_dir / MANIFEST_FILENAME,
    }


def _present_artifacts(paths: dict[str, Path]) -> list[str]:
    return [name for name, path in paths.items() if path.is_file()]


def _validate_manifest(
    manifest: dict[str, Any],
    *,
    chunk_count: int,
    embeddings: np.ndarray,
    corpus_path: Path,
    embeddings_path: Path,
) -> None:
    model = manifest.get("embedding_model")
    if not isinstance(model, dict):
        raise CorpusLoadError("manifest.json: missing embedding_model object")

    model_id = model.get("id")
    if model_id != EXPECTED_EMBEDDING_MODEL_ID:
        raise CorpusLoadError(
            "Embedding model mismatch: "
            f"app expects {EXPECTED_EMBEDDING_MODEL_ID!r}, "
            f"manifest has {model_id!r}. Refuse to start."
        )

    dims = model.get("dimensions", EXPECTED_EMBEDDING_DIM)
    if dims != EXPECTED_EMBEDDING_DIM:
        raise CorpusLoadError(
            f"Embedding dimensions mismatch: expected {EXPECTED_EMBEDDING_DIM}, "
            f"manifest has {dims}"
        )

    declared_count = manifest.get("chunk_count")
    if declared_count != chunk_count:
        raise CorpusLoadError(
            f"chunk_count mismatch: manifest={declared_count}, "
            f"corpus.jsonl lines={chunk_count}"
        )

    if embeddings.ndim != 2:
        raise CorpusLoadError(
            f"embeddings.npy must be 2-D (n_chunks, dim); got shape {embeddings.shape}"
        )

    n_rows, n_cols = embeddings.shape
    if n_rows != chunk_count:
        raise CorpusLoadError(
            f"row alignment failed: corpus has {chunk_count} chunks, "
            f"embeddings.npy has {n_rows} rows"
        )
    if n_cols != EXPECTED_EMBEDDING_DIM:
        raise CorpusLoadError(
            f"embeddings.npy dim {n_cols} != expected {EXPECTED_EMBEDDING_DIM}"
        )
    if embeddings.dtype != np.float32:
        raise CorpusLoadError(
            f"embeddings.npy dtype must be float32; got {embeddings.dtype}"
        )

    hashes = manifest.get("artifact_hashes")
    if not isinstance(hashes, dict):
        raise CorpusLoadError("manifest.json: missing artifact_hashes object")

    expected_corpus_hash = hashes.get(CORPUS_FILENAME)
    expected_embeddings_hash = hashes.get(EMBEDDINGS_FILENAME)
    if not expected_corpus_hash or not expected_embeddings_hash:
        raise CorpusLoadError(
            "manifest.json: artifact_hashes must include "
            f"{CORPUS_FILENAME} and {EMBEDDINGS_FILENAME}"
        )

    actual_corpus_hash = _sha256_file(corpus_path)
    if actual_corpus_hash != expected_corpus_hash:
        raise CorpusLoadError(
            f"{CORPUS_FILENAME} hash mismatch: "
            f"manifest={expected_corpus_hash}, file={actual_corpus_hash}"
        )

    actual_embeddings_hash = _sha256_file(embeddings_path)
    if actual_embeddings_hash != expected_embeddings_hash:
        raise CorpusLoadError(
            f"{EMBEDDINGS_FILENAME} hash mismatch: "
            f"manifest={expected_embeddings_hash}, file={actual_embeddings_hash}"
        )

    if "build_date" not in manifest:
        raise CorpusLoadError("manifest.json: missing build_date")


def _build_bm25(chunks: list[dict[str, Any]]) -> BM25Okapi:
    corpus_tokens: list[list[str]] = []
    for chunk in chunks:
        blob = " ".join(
            [
                str(chunk.get("citation") or ""),
                str(chunk.get("heading") or ""),
                str(chunk.get("text") or ""),
            ]
        )
        corpus_tokens.append(tokenize(blob))
    return BM25Okapi(corpus_tokens)


def _l2_normalize_rows(matrix: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms = np.maximum(norms, 1e-12)
    return (matrix / norms).astype(np.float32)


def _coverage_labels(chunks: list[dict[str, Any]], manifest: dict[str, Any]) -> list[str]:
    labels: list[str] = []
    sources = manifest.get("sources") or []
    if isinstance(sources, list):
        for source in sources:
            if isinstance(source, dict) and source.get("name"):
                labels.append(str(source["name"]))
    if labels:
        return labels
    # Fallback from chunk citations / authorities present
    seen: set[str] = set()
    for chunk in chunks:
        citation = str(chunk.get("citation") or "").split("(")[0].strip()
        if citation and citation not in seen:
            seen.add(citation)
            labels.append(citation)
        if len(labels) >= 8:
            break
    return labels or [
        "S.F. Admin. Code Ch. 37 (selected provisions)",
        "CA Civil Code §§ 1946.2, 1947.12 (AB 1482)",
        "CA Government Code § 7060 et seq. (Ellis Act)",
        "SF Rent Board guidance (when included)",
    ]


def load_corpus(build_dir: Path) -> CorpusState:
    """Load artifacts from build_dir, or return unloaded state if none exist yet."""
    build_dir = build_dir.resolve()
    paths = _artifact_paths(build_dir)
    present = _present_artifacts(paths)

    if not present:
        return CorpusState.unloaded(build_dir)

    missing = [name for name, path in paths.items() if not path.is_file()]
    if missing:
        raise CorpusLoadError(
            f"Incomplete build in {build_dir}: present={present}, missing={missing}"
        )

    with paths["manifest"].open("r", encoding="utf-8") as handle:
        try:
            manifest = json.load(handle)
        except json.JSONDecodeError as exc:
            raise CorpusLoadError(f"manifest.json: invalid JSON ({exc})") from exc

    if not isinstance(manifest, dict):
        raise CorpusLoadError("manifest.json: root must be an object")

    chunks = _read_jsonl(paths["corpus"])
    embeddings = np.load(paths["embeddings"])

    _validate_manifest(
        manifest,
        chunk_count=len(chunks),
        embeddings=embeddings,
        corpus_path=paths["corpus"],
        embeddings_path=paths["embeddings"],
    )

    normalized = _l2_normalize_rows(np.asarray(embeddings, dtype=np.float32))
    chunk_by_id = {
        str(chunk["chunk_id"]): chunk
        for chunk in chunks
        if chunk.get("chunk_id")
    }

    return CorpusState(
        loaded=True,
        chunks=chunks,
        embeddings=normalized,
        manifest=manifest,
        corpus_date=str(manifest["build_date"]),
        build_dir=build_dir,
        bm25=_build_bm25(chunks),
        aliases=load_aliases(),
        chunk_by_id=chunk_by_id,
        coverage_labels=_coverage_labels(chunks, manifest),
    )
