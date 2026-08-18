# SF Tenant Buddy

Staff-facing **source lookup** for SF and CA housing law. Built as a working demo for grassroots nonprofit tenant-counseling programs.

This tool **retrieves verbatim passages**. It does not generate text, summarize, or answer in natural language. That is intentional: counselors advise people facing eviction, and fabricated citations are unacceptable.

> **Not legal advice.** This is a source-lookup demo, not a substitute for an attorney. Fact-specific questions require attorney referral.
>
> **Demo corpus.** The default build is a curated seed (highlights of SF Admin Code Ch. 37, AB 1482, the Ellis Act, and Rent Board-style guides)—not a complete official code library. Re-verify passages against primary sources before relying on them in counseling. See [Corpus refresh](#corpus-refresh).

Full design: [`design.md`](design.md). License: [`LICENSE`](LICENSE).

## What this is / is not

| Is | Is not |
|---|---|
| Offline retrieval over a fixed corpus | An LLM chatbot |
| Cite-or-refuse responses with corpus date | Legal advice or case resolution |
| Local single-page UI in your browser | Multi-user hosted / cloud product |
| Runs on macOS, Windows, and Linux | Something you type `uvicorn` for every day |
| Quarterly maintainer ingestion | Network calls at query time |

Queries are never written to disk, logs, or telemetry.

---

## Everyday use (staff)

After a maintainer has installed the app **once** on the machine (see [Install](#install-once-per-machine) below), you only need the launcher.

### Start the app

Double-click the file for **your** operating system:

| Computer | Double-click this file | Do not use |
|----------|------------------------|------------|
| **macOS** | `Start SF Tenant Buddy.command` | The `.bat` file (Windows only) |
| **Windows** | `Start SF Tenant Buddy.bat` | The `.command` file (Mac only) |
| **Linux** | `start-sf-tenant-buddy.sh` | — |

What happens:

1. A small window opens and starts the local server  
2. Your browser opens to **http://127.0.0.1:8000**  
3. You search housing-law questions in the page  

**Leave the launcher window open while you use the tool.** Closing it stops the app.

### Search tips

- Ask like a counselor would (“owner move-in notice”, “OMI vacant unit”, “AB 1482 rent cap”)
- You either get **cited passages** (with corpus date, authority badge, and source link) or a clear **refusal** if nothing in the corpus matches confidently
- This is source lookup only — not legal advice; fact-specific questions need attorney referral

### Offline demo

Once install is done, turn Wi‑Fi off and use the launcher as usual. The app does not need the network to search.

### Troubleshooting (staff)

| Problem | What to try |
|---------|-------------|
| macOS won’t open `.command` | Right-click → **Open**. Or ask IT to run `chmod +x "Start SF Tenant Buddy.command"` |
| Wrong launcher for the OS | Mac → `.command` · Windows → `.bat` · Linux → `.sh` |
| Browser doesn’t open / error in the window | Ask a maintainer — usually the one-time install (venv, model, or corpus) wasn’t finished |
| App already running | Opening the launcher again should reuse http://127.0.0.1:8000 |

---

## Requirements

- **macOS, Windows, or Linux**
- **Python 3.11+** (for install only; staff use the launcher afterward)
- No network needed to **run** once the model and `data/build/` artifacts exist

---

## Install (once per machine)

A maintainer does this once. After that, staff use the launcher above.

### macOS / Linux

```bash
cd /path/to/SF-tenant-buddy
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[ingest]"
python -m ingest.download_model
python -m ingest.run
chmod +x "Start SF Tenant Buddy.command" start-sf-tenant-buddy.sh
```

### Windows

```bat
cd path\to\SF-tenant-buddy
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[ingest]"
python -m ingest.download_model
python -m ingest.run
```

Then double-click `Start SF Tenant Buddy.bat`.

### What install creates

| Path | Purpose |
|------|---------|
| `.venv/` | Python environment (local to this machine) |
| `data/models/` | ONNX embedding model (gitignored; download once) |
| `data/build/` | `corpus.jsonl`, `embeddings.npy`, `manifest.json` (search index) |

`python -m ingest.run --fetch` is experimental live download and may fail if sites block bots. Prefer the default seed build for demos.

### Linux desktop shortcut (optional)

1. Copy `sf-tenant-buddy.desktop.example` to a `.desktop` file  
2. Replace `PLACEHOLDER_PATH` with the full folder path  
3. Mark the `.sh` launcher executable and install the `.desktop` per your desktop environment  

---

## Maintainer / terminal run

Same behavior as the launchers:

```bash
source .venv/bin/activate    # Windows: .venv\Scripts\activate
python -m app.launch
```

Or with auto-reload while developing:

```bash
uvicorn app.main:app --reload
```

Shared launcher logic lives in [`app/launch.py`](app/launch.py). OS wrappers only call that module:

| File | Platform |
|------|----------|
| `Start SF Tenant Buddy.command` | macOS |
| `Start SF Tenant Buddy.bat` | Windows |
| `start-sf-tenant-buddy.sh` | Linux (and macOS from Terminal) |
| `sf-tenant-buddy.desktop.example` | Linux menu entry template |

---

## Layout

```
Start SF Tenant Buddy.command   # macOS double-click launcher
Start SF Tenant Buddy.bat       # Windows double-click launcher
start-sf-tenant-buddy.sh        # Linux launcher
sf-tenant-buddy.desktop.example # Linux desktop entry template
app/                            # offline query app + launch.py
ingest/                         # model download + corpus build
data/raw/                       # append-only source archives (not committed)
data/build/                     # search artifacts (commit when built)
data/models/                    # ONNX embedder (download; not committed)
glossary/                       # hand-curated query aliases
eval/                           # refusal / recall harness
design.md                       # full product specification
LICENSE                         # software license
```

---

## Evaluation / gate thresholds

```bash
python -m eval.run_eval
```

Seed-corpus results (re-check after corpus changes):

| Metric | Seed result |
|--------|-------------|
| Recall@5 (in-scope) | 100% |
| False refusal rate (in-scope) | 0% |
| Out-of-scope refusal rate | 100% (5/5) |
| Middle cases | all refused |

Gate signals (see `app/gate.py`):

- Dense cosine **floor** `0.70` (or `0.64` when BM25 rank ≤ 1)
- Dense **margin** vs mean of ranks 2–5 when top dense &lt; 0.85
- BM25/dense **agreement** within top-5
- Explicit **out-of-corpus markers** (Oakland, Section 8, emotional distress, etc.)

---

## Corpus refresh

```bash
source .venv/bin/activate    # Windows: .venv\Scripts\activate
python -m ingest.run
```

Run quarterly or on known ordinance amendments. If nobody runs it, the UI **corpus date** stamp makes staleness visible.

**Seed caveat:** default ingest builds a curated highlight corpus (Ch. 37 OMI/buyouts, AB 1482, Ellis, Rent Board guides) so the demo works without AmLegal automation. It is **not** a complete official publication of those codes. Re-verify passages against primary sources when expanding or before production counseling use; design §12 open questions still apply to full HTML/PDF fetch.
