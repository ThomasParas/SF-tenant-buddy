"""Build template context for cite-or-refuse responses (design §7.4)."""

from __future__ import annotations

from typing import Any

from app.loader import CorpusState

AUTHORITY_LABELS = {
    "primary": "Primary law",
    "guidance": "Guidance (not law)",
    "summary": "Summary",
}


def _parent_for(hit_chunk: dict[str, Any], corpus: CorpusState) -> dict[str, Any] | None:
    parent_id = hit_chunk.get("parent_id")
    if not parent_id:
        return None
    parent = corpus.chunk_by_id.get(str(parent_id))
    if not parent or parent.get("chunk_id") == hit_chunk.get("chunk_id"):
        return None
    return parent


def render_hit_context(
    hit: dict[str, Any],
    *,
    corpus: CorpusState,
) -> dict[str, Any]:
    """Map a ranked hit (+ optional parent) into template-safe fields."""
    chunk = hit["chunk"]
    parent = _parent_for(chunk, corpus)
    authority = str(chunk.get("authority") or "primary")
    return {
        "chunk_id": chunk.get("chunk_id"),
        "citation": chunk.get("citation"),
        "heading": chunk.get("heading"),
        "text": chunk.get("text"),
        "authority": authority,
        "authority_label": AUTHORITY_LABELS.get(authority, authority),
        "url": chunk.get("url"),
        "parent_citation": parent.get("citation") if parent else None,
        "parent_heading": parent.get("heading") if parent else None,
        "parent_text": parent.get("text") if parent else None,
        "rrf_score": hit.get("rrf_score"),
        "dense_score": hit.get("dense_score"),
    }


def render_refusal_context(*, corpus: CorpusState) -> dict[str, Any]:
    """Map a refusal into template-safe fields naming what the corpus covers."""
    return {
        "message": (
            "No matching provision was found in this corpus with enough confidence "
            "to cite. This tool only retrieves verbatim passages from its fixed "
            "collection — it does not answer questions outside that collection."
        ),
        "coverage": list(corpus.coverage_labels),
    }


def build_response_context(
    *,
    query: str,
    corpus: CorpusState,
    hits: list[dict[str, Any]],
    refused: bool,
) -> dict[str, Any]:
    """Assemble the full template context for a search response."""
    results: list[dict[str, Any]] = []
    if not refused:
        # Prefer primary over guidance in the visible list while keeping RRF order
        ordered = sorted(
            hits,
            key=lambda h: (
                0 if h["chunk"].get("authority") == "primary" else 1,
                -float(h.get("rrf_score") or 0.0),
            ),
        )
        results = [render_hit_context(hit, corpus=corpus) for hit in ordered[:5]]

    return {
        "query": query,
        "corpus_date": corpus.corpus_date,
        "corpus_loaded": corpus.loaded,
        "chunk_count": len(corpus.chunks) if corpus.loaded else 0,
        "refused": refused,
        "refusal": render_refusal_context(corpus=corpus) if refused else None,
        "results": results,
        "has_query": bool(query.strip()),
    }
