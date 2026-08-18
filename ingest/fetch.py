"""Fetch raw source bytes and archive them under data/raw/ (append-only).

Online, maintainer-run only. Never called from the query app.
Full AmLegal automation is pending design §12 open questions; use manual archive
notes in sources.yaml when blocked.
"""

from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import yaml

try:
    import httpx
except ImportError:  # pragma: no cover
    httpx = None  # type: ignore


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_sources(sources_path: Path) -> list[dict[str, Any]]:
    with sources_path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    sources = data.get("sources", [])
    if not isinstance(sources, list):
        return []
    return [s for s in sources if isinstance(s, dict)]


def fetch_sources(sources_path: Path, raw_dir: Path) -> list[dict[str, Any]]:
    """Download each source url_hint into raw_dir; skip if archive already exists.

    Returns a list of provenance records written alongside each file.
    """
    if httpx is None:
        raise RuntimeError(
            "httpx is required for fetch. Install with: pip install -e '.[ingest]'"
        )

    raw_dir.mkdir(parents=True, exist_ok=True)
    records: list[dict[str, Any]] = []
    sources = load_sources(sources_path)

    with httpx.Client(follow_redirects=True, timeout=60.0) as client:
        for source in sources:
            source_id = str(source.get("id") or "unknown")
            url = str(source.get("url_hint") or "").strip()
            if not url:
                continue
            host = urlparse(url).netloc.replace(".", "_")
            stem = f"{source_id}__{host}"
            out_path = raw_dir / f"{stem}.bin"
            meta_path = raw_dir / f"{stem}.json"
            if out_path.is_file() and meta_path.is_file():
                records.append(json.loads(meta_path.read_text(encoding="utf-8")))
                continue

            # AmLegal and some gov portals may block bots — surface failure clearly.
            response = client.get(
                url,
                headers={"User-Agent": "sf-tenant-buddy-ingest/0.1 (nonprofit research)"},
            )
            if response.status_code >= 400:
                raise RuntimeError(
                    f"Fetch failed for {source_id} ({url}): HTTP {response.status_code}. "
                    "If AmLegal blocks automation, archive manually and document in "
                    "ingest/sources.yaml (design §12)."
                )

            payload = response.content
            digest = _sha256_bytes(payload)
            out_path.write_bytes(payload)
            record = {
                "id": source_id,
                "requested_url": url,
                "resolved_url": str(response.url),
                "fetched": date.today().isoformat(),
                "sha256": digest,
                "path": out_path.name,
                "content_type": response.headers.get("content-type"),
                "authority": source.get("authority"),
                "name": source.get("name"),
            }
            meta_path.write_text(json.dumps(record, indent=2), encoding="utf-8")
            records.append(record)
            print(f"archived {source_id} sha256={digest[:12]}…")

    return records
