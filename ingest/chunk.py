"""Chunk on legal hierarchy (or Q&A pairs for guidance), never fixed token windows.

The seed corpus path uses hand-authored hierarchy chunks. Full auto-chunking of
parsed HTML is intentionally conservative: split on section headings when found.
"""

from __future__ import annotations

import re
from typing import Any

_SECTION_RE = re.compile(
    r"(?=^(?:Section|Sec\.|§)\s*[\d]+[\w\.-]*)",
    re.MULTILINE | re.IGNORECASE,
)


def chunk_document(parsed: dict[str, Any], *, source: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Return chunk objects matching the corpus.jsonl schema from parsed text."""
    text = (parsed.get("text") or "").strip()
    if not text:
        return []

    source = source or {}
    source_id = str(source.get("id") or "source")
    authority = str(source.get("authority") or "primary")
    url = str(source.get("resolved_url") or source.get("url_hint") or "")
    sha = str(source.get("sha256") or "")
    fetched = str(source.get("fetched") or "")

    parts = [p.strip() for p in _SECTION_RE.split(text) if p.strip()]
    if len(parts) <= 1:
        parts = [text]

    chunks: list[dict[str, Any]] = []
    for i, part in enumerate(parts):
        heading = part.split("\n", 1)[0][:120]
        chunk_id = f"{source_id}-{i + 1}"
        chunks.append(
            {
                "chunk_id": chunk_id,
                "citation": f"{source.get('name') or source_id} — part {i + 1}",
                "hierarchy": [source_id, f"{source_id}-{i + 1}"],
                "heading": heading,
                "text": part,
                "parent_id": source_id if i > 0 else None,
                "authority": authority,
                "url": url,
                "source_sha256": sha,
                "source_fetched": fetched,
            }
        )
    return chunks
