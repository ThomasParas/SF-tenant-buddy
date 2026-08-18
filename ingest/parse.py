"""Parse archived HTML/PDF into structured text with hierarchy preserved."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

_WS_RE = re.compile(r"[ \t]+")
_BLANK_RE = re.compile(r"\n{3,}")


def normalize_text(text: str) -> str:
    """Whitespace normalize + light PDF hyphenation repair. Does not change wording."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # Join hyphenated line breaks common in PDFs: "land-\nlord" -> "landlord"
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)
    text = "\n".join(_WS_RE.sub(" ", line).strip() for line in text.split("\n"))
    text = _BLANK_RE.sub("\n\n", text)
    return text.strip()


def parse_raw(raw_path: Path) -> dict[str, Any]:
    """Extract text from HTML or PDF bytes on disk."""
    data = raw_path.read_bytes()
    suffix = raw_path.suffix.lower()
    text = ""
    fmt = "unknown"

    if suffix in {".html", ".htm"} or b"<html" in data[:1000].lower():
        fmt = "html"
        try:
            from bs4 import BeautifulSoup
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError(
                "beautifulsoup4 required to parse HTML. pip install -e '.[ingest]'"
            ) from exc
        soup = BeautifulSoup(data, "lxml")
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()
        text = soup.get_text("\n")
    elif suffix == ".pdf" or data[:4] == b"%PDF":
        fmt = "pdf"
        try:
            from pypdf import PdfReader
            import io
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError(
                "pypdf required to parse PDF. pip install -e '.[ingest]'"
            ) from exc
        reader = PdfReader(io.BytesIO(data))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
    else:
        # Generic text fallback
        fmt = "text"
        text = data.decode("utf-8", errors="replace")

    return {
        "path": str(raw_path),
        "format": fmt,
        "text": normalize_text(text),
        "hierarchy_hint": [],
    }
