"""Load and apply hand-curated glossary aliases (design §7.2, §11)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

DEFAULT_ALIASES_PATH = (
    Path(__file__).resolve().parent.parent / "glossary" / "aliases.yaml"
)


def load_aliases(path: Path | None = None) -> list[dict[str, Any]]:
    """Return alias entries from glossary/aliases.yaml."""
    aliases_path = path or DEFAULT_ALIASES_PATH
    if not aliases_path.is_file():
        return []
    with aliases_path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    entries = data.get("aliases", [])
    if not isinstance(entries, list):
        return []
    return [e for e in entries if isinstance(e, dict) and e.get("term")]


def _entry_triggers(entry: dict[str, Any]) -> list[str]:
    term = str(entry.get("term", "")).strip()
    alias_list = [str(a).strip() for a in (entry.get("aliases") or [])]
    return [t for t in [term, *alias_list] if t]


def matching_alias_entries(query: str, aliases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return matched alias entries, preferring specific (digit-bearing) triggers.

    Example: query contains both 'AB 1482' and 'just cause' → keep AB 1482, drop bare
    'just cause' so SF §37.9 does not steal statewide questions.
    """
    lowered = query.lower()
    matched: list[tuple[int, bool, dict[str, Any]]] = []
    for entry in aliases:
        triggers = _entry_triggers(entry)
        hit = next((t for t in triggers if t.lower() in lowered), None)
        if not hit:
            continue
        specific = any(any(ch.isdigit() for ch in t) for t in triggers)
        matched.append((len(hit), specific, entry))

    if not matched:
        return []

    has_specific = any(specific for _, specific, _ in matched)
    if has_specific:
        matched = [m for m in matched if m[1]]

    matched.sort(key=lambda item: item[0], reverse=True)
    kept: list[dict[str, Any]] = []
    kept_terms: list[str] = []
    for _, _, entry in matched:
        term = str(entry.get("term") or "").lower()
        if any(term and term != kt and term in kt for kt in kept_terms):
            continue
        kept.append(entry)
        kept_terms.append(term)
    return kept


def expand_query(query: str, aliases: list[dict[str, Any]]) -> str:
    """Append canonical terms / citation hints when alias strings appear in the query."""
    raw = query.strip()
    if not raw:
        return raw

    lowered = raw.lower()
    extras: list[str] = []
    for entry in matching_alias_entries(raw, aliases):
        term = str(entry.get("term", "")).strip()
        citation_hint = str(entry.get("citation_hint") or "").strip()
        if term and term.lower() not in lowered:
            extras.append(term)
        if citation_hint and citation_hint.lower() not in lowered:
            extras.append(citation_hint)

    if not extras:
        return raw
    return f"{raw} {' '.join(extras)}"
