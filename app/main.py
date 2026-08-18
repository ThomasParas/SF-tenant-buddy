"""FastAPI entrypoint: startup load + cite-or-refuse search UI (design §7).

No network calls. No query persistence.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.embedder import EmbedderError, QueryEmbedder
from app.gate import should_refuse
from app.loader import CorpusLoadError, CorpusState, load_corpus
from app.render import build_response_context
from app.retrieval import retrieve

_APP_DIR = Path(__file__).resolve().parent
_PROJECT_ROOT = _APP_DIR.parent
_BUILD_DIR = _PROJECT_ROOT / "data" / "build"
_TEMPLATES_DIR = _APP_DIR / "templates"

templates = Jinja2Templates(directory=str(_TEMPLATES_DIR))


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Load build artifacts (+ embedder when corpus present); refuse on validation failure."""
    try:
        corpus = load_corpus(_BUILD_DIR)
    except CorpusLoadError as exc:
        raise RuntimeError(
            f"Corpus validation failed — refusing to start.\n{exc}"
        ) from exc

    embedder: QueryEmbedder | None = None
    if corpus.loaded:
        try:
            embedder = QueryEmbedder()
        except EmbedderError as exc:
            raise RuntimeError(
                f"Corpus is present but embedding model failed to load — "
                f"refusing to start.\n{exc}"
            ) from exc

    app.state.corpus = corpus
    app.state.embedder = embedder
    yield


app = FastAPI(
    title="SF Tenant Buddy",
    docs_url=None,
    redoc_url=None,
    lifespan=lifespan,
)


@app.get("/", response_class=HTMLResponse)
def handle_index(request: Request, q: str = "") -> HTMLResponse:
    """Serve the single-page lookup UI; run retrieval when q is provided."""
    corpus: CorpusState = request.app.state.corpus
    embedder: QueryEmbedder | None = request.app.state.embedder
    query = (q or "").strip()

    context = {
        "query": query,
        "corpus_date": corpus.corpus_date,
        "corpus_loaded": corpus.loaded,
        "chunk_count": len(corpus.chunks) if corpus.loaded else 0,
        "refused": False,
        "refusal": None,
        "results": [],
        "has_query": bool(query),
        "error": None,
    }

    if query and corpus.loaded and embedder is not None:
        hits = retrieve(query, corpus, embedder)
        refused = should_refuse(hits, query=query)
        context.update(
            build_response_context(
                query=query,
                corpus=corpus,
                hits=hits,
                refused=refused,
            )
        )
    elif query and not corpus.loaded:
        context["error"] = (
            "Corpus is not built yet. Run the ingest bootstrap before searching."
        )

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context=context,
    )
