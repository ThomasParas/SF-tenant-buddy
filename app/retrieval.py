"""Hybrid retrieval: alias expand → BM25 → dense → Reciprocal Rank Fusion (design §7.2)."""

from __future__ import annotations

from typing import Any

import numpy as np

from app.embedder import QueryEmbedder
from app.glossary import expand_query, matching_alias_entries
from app.loader import CorpusState, tokenize

RRF_K = 60
AUTHORITY_RANK = {"primary": 0, "guidance": 1, "summary": 2}


def _rrf_fuse(
    ranked_lists: list[list[int]],
    *,
    k: int = RRF_K,
) -> dict[int, float]:
    scores: dict[int, float] = {}
    for ranked in ranked_lists:
        for rank, idx in enumerate(ranked):
            scores[idx] = scores.get(idx, 0.0) + 1.0 / (k + rank + 1)
    return scores


def _top_indices_from_scores(scores: np.ndarray, top_k: int) -> list[int]:
    if scores.size == 0:
        return []
    k = min(top_k, scores.size)
    part = np.argpartition(scores, -k)[-k:]
    ordered = part[np.argsort(scores[part])[::-1]]
    return [int(i) for i in ordered]


def _alias_citation_scores(
    query: str,
    corpus: CorpusState,
) -> np.ndarray:
    """Boost chunks that match glossary citation hints / terms present in the query."""
    scores = np.zeros(len(corpus.chunks), dtype=np.float64)
    for entry in matching_alias_entries(query, corpus.aliases):
        term = str(entry.get("term") or "").lower()
        hint = str(entry.get("citation_hint") or "").lower()
        alias_list = [str(a).lower() for a in (entry.get("aliases") or [])]
        for idx, chunk in enumerate(corpus.chunks):
            blob = " ".join(
                [
                    str(chunk.get("citation") or ""),
                    str(chunk.get("heading") or ""),
                    str(chunk.get("text") or ""),
                ]
            ).lower()
            bump = 0.0
            if hint and hint in blob:
                bump += 3.0
            if term and term in blob:
                bump += 2.0
            for alias in alias_list:
                if alias and alias in blob:
                    bump += 1.0
            # Prefer primary law over guidance when alias matches
            if bump and chunk.get("authority") == "primary":
                bump += 0.5
            scores[idx] += bump
    return scores


def retrieve(
    query: str,
    corpus: CorpusState,
    embedder: QueryEmbedder,
    *,
    top_k: int = 10,
    candidate_pool: int = 50,
) -> list[dict[str, Any]]:
    """Return ranked chunk hits with ranks/scores (pre-gate)."""
    if not corpus.loaded or corpus.embeddings is None or corpus.bm25 is None:
        return []

    expanded = expand_query(query, corpus.aliases)
    query_tokens = tokenize(expanded)
    if not query_tokens:
        return []

    bm25_scores = np.asarray(corpus.bm25.get_scores(query_tokens), dtype=np.float64)
    bm25_ranked = _top_indices_from_scores(bm25_scores, candidate_pool)

    query_vec = embedder.encode(expanded)
    dense_scores = corpus.embeddings @ query_vec
    dense_ranked = _top_indices_from_scores(dense_scores, candidate_pool)

    alias_scores = _alias_citation_scores(query, corpus)
    ranked_lists = [bm25_ranked, dense_ranked]
    if float(alias_scores.max(initial=0.0)) > 0:
        alias_ranked = _top_indices_from_scores(alias_scores, candidate_pool)
        ranked_lists.append(alias_ranked)

    rrf_scores = _rrf_fuse(ranked_lists)
    fused = sorted(rrf_scores.items(), key=lambda item: item[1], reverse=True)

    bm25_rank_of = {idx: rank for rank, idx in enumerate(bm25_ranked)}
    dense_rank_of = {idx: rank for rank, idx in enumerate(dense_ranked)}

    hits: list[dict[str, Any]] = []
    for idx, rrf_score in fused[:top_k]:
        chunk = corpus.chunks[idx]
        hits.append(
            {
                "index": idx,
                "chunk": chunk,
                "rrf_score": float(rrf_score),
                "bm25_score": float(bm25_scores[idx]),
                "dense_score": float(dense_scores[idx]),
                "bm25_rank": bm25_rank_of.get(idx),
                "dense_rank": dense_rank_of.get(idx),
            }
        )

    hits.sort(
        key=lambda h: (
            -h["rrf_score"],
            AUTHORITY_RANK.get(str(h["chunk"].get("authority") or "summary"), 9),
        )
    )
    return hits
