"""Embed chunks with BAAI/bge-small-en-v1.5 via ONNX; emit float32 row-aligned matrix."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from app.embedder import QueryEmbedder


def embed_chunks(chunks: list[dict[str, Any]], out_path: Path) -> np.ndarray:
    """Embed heading+text for each chunk; write embeddings.npy; return array."""
    embedder = QueryEmbedder()
    texts = [
        f"{chunk.get('heading', '')} {chunk.get('text', '')}".strip()
        for chunk in chunks
    ]
    vectors = embedder.encode(texts)
    if vectors.ndim == 1:
        vectors = vectors.reshape(1, -1)
    vectors = np.asarray(vectors, dtype=np.float32)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    np.save(out_path, vectors)
    return vectors
