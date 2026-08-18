"""Evaluation harness: recall@5, out-of-scope refusal rate, false refusals (design §9)."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import yaml

from app.embedder import QueryEmbedder
from app.gate import should_refuse
from app.loader import load_corpus
from app.retrieval import retrieve

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_QUESTIONS = Path(__file__).resolve().parent / "questions.yaml"
DEFAULT_BUILD = ROOT / "data" / "build"


def _load_questions(path: Path) -> list[dict[str, Any]]:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    questions = data.get("questions", [])
    return [q for q in questions if isinstance(q, dict)]


def run_eval(questions_path: Path, build_dir: Path | None = None) -> dict[str, Any]:
    """Load questions.yaml, run retrieve+gate, return summary metrics."""
    corpus = load_corpus(build_dir or DEFAULT_BUILD)
    if not corpus.loaded:
        raise SystemExit(f"No corpus loaded from {build_dir or DEFAULT_BUILD}")
    embedder = QueryEmbedder()
    questions = _load_questions(questions_path)

    in_scope = [q for q in questions if q.get("kind") == "in_scope"]
    out_scope = [q for q in questions if q.get("kind") == "out_of_scope"]
    middle = [q for q in questions if q.get("kind") == "middle"]

    recall_hits = 0
    false_refusals = 0
    for q in in_scope:
        query = str(q.get("query") or "")
        hits = retrieve(query, corpus, embedder)
        refused = should_refuse(hits, query=query)
        if refused:
            false_refusals += 1
            continue
        expect = q.get("expect") or {}
        needle = str(expect.get("citation_contains") or "").lower()
        top = hits[:5]
        if needle and any(
            needle in str(h["chunk"].get("citation") or "").lower() for h in top
        ):
            recall_hits += 1
        elif not needle and top:
            recall_hits += 1

    out_refusals = 0
    for q in out_scope:
        query = str(q.get("query") or "")
        hits = retrieve(query, corpus, embedder)
        if should_refuse(hits, query=query):
            out_refusals += 1

    middle_rows = []
    for q in middle:
        query = str(q.get("query") or "")
        hits = retrieve(query, corpus, embedder)
        refused = should_refuse(hits, query=query)
        middle_rows.append(
            {
                "id": q.get("id"),
                "refused": refused,
                "top_citation": hits[0]["chunk"].get("citation") if hits else None,
            }
        )

    metrics = {
        "n_in_scope": len(in_scope),
        "n_out_of_scope": len(out_scope),
        "n_middle": len(middle),
        "recall_at_5": (recall_hits / len(in_scope)) if in_scope else 0.0,
        "false_refusal_rate": (false_refusals / len(in_scope)) if in_scope else 0.0,
        "out_of_scope_refusal_rate": (out_refusals / len(out_scope)) if out_scope else 0.0,
        "out_of_scope_refusals": out_refusals,
        "middle": middle_rows,
    }
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description="Run SF Tenant Buddy eval harness")
    parser.add_argument("--questions", type=Path, default=DEFAULT_QUESTIONS)
    parser.add_argument("--build-dir", type=Path, default=DEFAULT_BUILD)
    args = parser.parse_args()
    metrics = run_eval(args.questions, args.build_dir)
    print("=== SF Tenant Buddy eval ===")
    print(f"Recall@5 (in-scope):           {metrics['recall_at_5']:.2%}")
    print(f"False refusal rate (in-scope): {metrics['false_refusal_rate']:.2%}")
    print(
        f"Out-of-scope refusal rate:     {metrics['out_of_scope_refusal_rate']:.2%} "
        f"({metrics['out_of_scope_refusals']}/{metrics['n_out_of_scope']})"
    )
    print("Middle cases:")
    for row in metrics["middle"]:
        print(f"  - {row['id']}: refused={row['refused']} top={row['top_citation']}")


if __name__ == "__main__":
    main()
