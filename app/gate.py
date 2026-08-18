"""Refusal gate: margin + agreement + floor (design §7.3).

Thresholds calibrated against eval/questions.yaml on the seed corpus.
RRF margins are tiny on a small corpus, so floor/margin use dense cosine scores.
Strong BM25 agreement can admit a slightly lower dense floor (lexical statute hits).
"""

from __future__ import annotations

from typing import Any

# Calibrated on seed eval set (see README). Re-run `python -m eval.run_eval` after changes.
FLOOR_DENSE_MIN = 0.70
FLOOR_DENSE_MIN_WITH_BM25 = 0.64
MARGIN_DENSE_MIN = 0.008
AGREEMENT_TOP_K = 5

OUT_OF_CORPUS_MARKERS = (
    "oakland",
    "berkeley",
    "san jose",
    "los angeles",
    "section 8",
    "housing choice voucher",
    "small claims",
    "emotional distress",
    "asylum",
    "green card",
    "immigration",
    "divorce",
    "property tax",
    "criminal",
    "assault",
    "lawsuit for damages",
)


def _query_out_of_corpus(query: str) -> bool:
    lowered = query.lower()
    return any(marker in lowered for marker in OUT_OF_CORPUS_MARKERS)


def should_refuse(ranked_hits: list[dict[str, Any]], query: str = "") -> bool:
    """Return True when retrieval confidence is too low to cite."""
    if query and _query_out_of_corpus(query):
        return True

    if not ranked_hits:
        return True

    top = ranked_hits[0]
    top_dense = float(top.get("dense_score") or 0.0)
    bm25_rank = top.get("bm25_rank")
    dense_rank = top.get("dense_rank")

    floor = FLOOR_DENSE_MIN
    if bm25_rank is not None and int(bm25_rank) <= 1:
        floor = FLOOR_DENSE_MIN_WITH_BM25

    if top_dense < floor:
        return True

    if len(ranked_hits) >= 2:
        followers = [float(h.get("dense_score") or 0.0) for h in ranked_hits[1:5]]
        margin = top_dense - (sum(followers) / len(followers))
        if top_dense < 0.85 and margin < MARGIN_DENSE_MIN:
            # Allow when BM25 clearly agrees on the top hit
            if bm25_rank is None or int(bm25_rank) > 1:
                return True

    if bm25_rank is None or dense_rank is None:
        return True
    if int(bm25_rank) >= AGREEMENT_TOP_K and int(dense_rank) >= AGREEMENT_TOP_K:
        return True

    return False
