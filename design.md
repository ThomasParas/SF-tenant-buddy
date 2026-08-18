# SF Tenant Law Lookup — Design Specification

**Status:** Ready for implementation
**Audience:** Execution agent
**Purpose:** A staff-facing legal source lookup tool, built as a working demonstration for grassroots nonprofit tenant-counseling programs (including organizations serving immigrant communities in San Francisco).

---

## 1. Read This First

This tool retrieves and displays verbatim passages of housing law. **It does not generate text.** It has no LLM in the request path, no summarization step, and no natural-language answer synthesis.

This is a deliberate architectural decision, not an oversight or a v1 limitation. The rest of this document depends on it.

### Why the constraint exists

The users are tenant counselors, not attorneys, advising people facing eviction. A fabricated statute section or a subtly wrong paraphrase can contribute to someone losing their housing. Legal citations are unusually easy for language models to hallucinate — section numbers are a high-frequency, low-semantic-constraint format, and wrong output is visually indistinguishable from correct output.

Because the tool cannot generate text, it **cannot fabricate a citation**. That is a structural guarantee rather than a mitigation, and it is the single most important property of the system.

### Do not add

The following will be proposed by instinct during implementation. All are out of scope and would break the tool's core guarantee:

| Do not add | Why |
|---|---|
| An LLM to summarize or answer | Reintroduces hallucination on legal text. The passage *is* the answer. |
| Rewriting, condensing, or "cleaning up" retrieved text | Source wording must be byte-identical to the original. |
| Drafting letters, notices, or correspondence | Counselors are not attorneys; generating adversarial legal correspondence changes what the organization is doing legally. |
| A vector database (Chroma, pgvector, Qdrant, FAISS) | Corpus is ~3k chunks. A numpy matrix multiply is sub-millisecond. A database is a service someone must maintain. |
| Network calls at query time | The tool must run fully offline. See §2. |
| User accounts, sessions, analytics, query logging | Queries will contain client details. Storing them creates a records-exposure risk for an immigrant-serving organization. |

If a requirement appears to demand one of these, stop and surface the conflict rather than resolving it independently.

---

## 2. Non-Negotiable Requirements

1. **No network access at query time.** The app must run with networking fully disabled. This will be demonstrated live with wifi turned off.
2. **No generation.** Output is retrieved text, verbatim, plus metadata.
3. **Cite or refuse.** Every response either shows a passage with its citation and source link, or explicitly declines. There is no third state and no hedged partial answer.
4. **Corpus date on every response.** Users must always see how current the law is. Staleness must be visible, never silent.
5. **No query persistence.** Queries are not written to disk, logs, or telemetry.
6. **Source text is immutable.** Whitespace normalization and PDF hyphenation repair are permitted. Changing wording is not.

---

## 3. Scope

### In scope
- Retrieval over a fixed, pre-built corpus of SF and CA housing law
- Hybrid lexical + semantic search with a calibrated refusal gate
- A single-page local web UI
- A separate, offline-run ingestion pipeline
- An evaluation harness measuring refusal behavior

### Out of scope
- Client data of any kind. The system never touches it.
- Case management, intake, scheduling
- Multi-user deployment, hosting, authentication
- Tagalog translation of legal text (deliberate — unreviewed machine translation of law is unacceptable for this organization)
- Temporal/historical versioning of ordinances (see §11)

---

## 4. Corpus

Four sources. Expected locations given below; **the agent must resolve and verify canonical URLs at ingestion time and record the resolved URL in the manifest** rather than trusting these paths.

| Source | Authority tier | Expected location |
|---|---|---|
| SF Administrative Code Ch. 37 (Residential Rent Stabilization and Arbitration Ordinance) | `primary` | American Legal Publishing code library (`codelibrary.amlegal.com`) |
| SF Rent Board fact sheets and topic guides | `guidance` | `sf.gov` Rent Board section |
| CA Civil Code §§ 1946.2, 1947.12 (AB 1482) | `primary` | `leginfo.legislature.ca.gov` |
| CA Government Code § 7060 et seq. (Ellis Act) | `primary` | `leginfo.legislature.ca.gov` |

Emphasis within Ch. 37 on § 37.9 (just cause for eviction, including owner move-in) and § 37.9B (buyout negotiations), as these dominate counselor query volume.

**Authority tiering matters.** Rent Board fact sheets are plain-language guidance, not law. The distinction must be preserved in metadata and surfaced in the UI. Guidance never outranks primary source text in display order.

Expected total: roughly 3,000 chunks, ~5 MB of build artifacts.

---

## 5. Architecture

Two programs with a hard boundary between them.

```
INGESTION (online, run quarterly, by a maintainer)
  fetch → archive raw → parse → chunk → embed → emit artifacts
                                                      │
                                          committed to the repo
                                                      │
                                                      ▼
QUERY APP (offline, always)
  load artifacts → alias expand → BM25 + dense → RRF → gate → render
```

Build artifacts are **committed to version control**, not downloaded at runtime.

### Why artifacts are committed rather than fetched on startup

- Startup fetching breaks the offline guarantee.
- Source URLs rot and sites go down; the tool would fail on a random morning for reasons nobody at the organization could diagnose.
- The corpus could change silently between runs, making the tool's behavior irreproducible. For legal retrieval, the corpus *is* the product and must be versioned like one.

---

## 6. Ingestion Pipeline

### 6.1 Fetch and archive

Download raw bytes. Before any parsing, write to `data/raw/` alongside a SHA256 hash and fetch timestamp. **This layer is append-only and never mutated.** It is the provenance record, and every downstream artifact must be reproducible from it.

### 6.2 Parse

Extract text from HTML and PDF. Normalize whitespace, repair PDF hyphenation and ligatures. Preserve the document's structural hierarchy — this is the critical output of this stage, not an incidental one.

### 6.3 Chunk

**Chunk on the legal hierarchy, never on fixed token windows.** Fixed-size chunking destroys the citation property that makes this tool trustworthy.

Statutory text nests naturally: § 37.9 → (a) → (8) → (i). Chunk at the leaf level, with each chunk carrying its complete ancestral path.

Rent Board fact sheets are Q&A-shaped; chunk one question-answer pair per chunk.

**Chunk schema:**

```json
{
  "chunk_id": "sfadmin-37.9-a-8",
  "citation": "S.F. Admin. Code § 37.9(a)(8)",
  "hierarchy": ["37", "37.9", "37.9(a)", "37.9(a)(8)"],
  "heading": "Just cause — owner move-in",
  "text": "<verbatim source text, never altered>",
  "parent_id": "sfadmin-37.9-a",
  "authority": "primary",
  "url": "https://...#37.9",
  "source_sha256": "…",
  "source_fetched": "2026-07-28"
}
```

Two fields carry more weight than they appear to:

- **`parent_id`** — § 37.9(a)(8) is meaningless without the (a) preamble that governs it. Retrieval targets the leaf; display includes the parent. A counselor must never read a fragment stripped of its governing context.
- **`authority`** — `primary` | `guidance` | `summary`. Drives display ordering and the UI badge.

### 6.4 Embed

Model: **`BAAI/bge-small-en-v1.5`** (384 dimensions), exported to ONNX. Chosen for CPU inference, small size, permissive license, and strong retrieval performance at this scale.

Embed `heading + text` concatenated. Output a float32 array, **row-aligned by index to `corpus.jsonl`**.

### 6.5 Emit

| Artifact | Contents |
|---|---|
| `data/build/corpus.jsonl` | One chunk object per line |
| `data/build/embeddings.npy` | float32 `(n_chunks, 384)`, row-aligned to the JSONL |
| `data/build/manifest.json` | Build date, per-source URL + SHA256 + fetch date, embedding model identity and revision, chunk count, artifact hashes |

**The embedding model identity in the manifest is load-bearing.** If the query app's embedding model does not match the one recorded in the manifest, stored vectors are meaningless and retrieval silently returns nonsense. The app must verify this on startup and **refuse to start on mismatch** with an explicit error.

---

## 7. Query Application

### 7.1 Startup

1. Load `corpus.jsonl` into memory
2. Load `embeddings.npy` via `numpy.load`
3. Validate manifest: embedding model match, row count match, artifact hashes
4. Build the BM25 index in memory
5. Load the glossary alias map

Target: under two seconds. No database, no persistent index, no external service.

### 7.2 Retrieval path

1. **Alias expansion** — glossary lookup on the raw query. `OMI` → `owner move-in` → `37.9(a)(8)`. Hand-curated synonyms outperform any model here, and non-technical staff can audit and extend them.
2. **BM25** over `text + heading + citation`. Statutory language is dense with exact terms where lexical matching beats semantics.
3. **Dense retrieval** — embed query, cosine similarity via `embeddings @ query_vec`. Full matrix scan; no index needed at this scale.
4. **Reciprocal Rank Fusion** to combine (1)–(3). `score = Σ 1/(k + rank)`, `k = 60`. No tuning required.
5. **Confidence gate** — see §7.3. Refuse or continue.
6. **Parent expansion** — walk `parent_id` up one level, include ancestral text in display.
7. **Render** — see §7.4.

### 7.3 Refusal gate

Do not use a bare cosine threshold. Absolute similarity scores are unstable across query phrasings and will produce both false refusals and false confidence.

Use three composite signals:

- **Margin** — separation between the top result and results 2–5. If everything scores alike, retrieval failed to discriminate and the tool should refuse.
- **Agreement** — do BM25 and dense rankings converge on the same top results? Divergence signals low confidence.
- **Floor** — an absolute minimum score, as a backstop only.

Thresholds are **calibrated empirically against the eval set** (§9), not chosen by intuition. Record the chosen values and their measured performance in the README.

On refusal, state plainly that the corpus contains no matching provision and list what the corpus does cover. Never offer a partial or hedged answer.

### 7.4 Response rendering

Every non-refusal response displays:

- Parent context, then the matched passage, **verbatim**
- Full formal citation
- Authority badge (primary law vs. guidance)
- Deep link to the official source
- **Corpus date stamp** — always visible, never collapsed
- A standing note that this is source lookup, not legal advice, and fact-specific questions require attorney referral

### 7.5 UI

One HTML page: search box, results list, corpus date in a persistent header. Server-rendered from a single Jinja template. No build step, no bundler, no JS framework.

Legibility of long statutory text is the only real design requirement — generous line height, constrained measure, clear hierarchy between parent context and matched passage.

---

## 8. Stack and Layout

**Dependencies (deliberately minimal):**

```
onnxruntime      # embeddings without the torch dependency
numpy
rank_bm25
fastapi
uvicorn
jinja2
```

ONNX Runtime rather than `sentence-transformers` specifically to avoid pulling in PyTorch. Installation must be survivable by someone who is not an engineer — that is a real requirement, given who maintains this after handoff.

```
sf-tenant-buddy/
├── README.md
├── design.md
├── pyproject.toml
├── ingest/
│   ├── sources.yaml          # source URLs, authority tiers, parser hints
│   ├── fetch.py
│   ├── parse.py
│   ├── chunk.py
│   └── embed.py
├── app/
│   ├── main.py               # FastAPI, routes
│   ├── retrieval.py          # BM25 + dense + RRF
│   ├── gate.py               # refusal logic
│   ├── render.py
│   └── templates/index.html
├── data/
│   ├── raw/                  # archived bytes + hashes, append-only
│   └── build/                # corpus.jsonl, embeddings.npy, manifest.json
├── glossary/
│   └── aliases.yaml
└── eval/
    ├── questions.yaml
    └── run_eval.py
```

---

## 9. Evaluation

The eval measures **refusal behavior**, not just retrieval quality. This is the artifact that turns "I tested it" into a defensible claim.

`eval/questions.yaml` — approximately 40 counselor-style questions:

- **~25 in-scope**, each with an expected chunk or citation
- **~10 out-of-scope**, expected result: refusal (e.g. emotional distress claims, criminal matters, immigration law)
- **~5 hard middle cases** — questions that *sound* in-scope but are not covered. Oakland or Berkeley rules. Small claims procedure. Section 8 administration. These are the ones that reveal whether the gate actually works; obvious out-of-scope questions are trivially caught.

`eval/run_eval.py` reports:

- Recall@5 on in-scope questions
- **Refusal rate on out-of-scope questions — target 10/10**
- False refusal rate on in-scope questions
- Behavior on middle cases, itemized

Gate thresholds are tuned against this set. The headline number for the demo is the out-of-scope refusal rate.

---

## 10. Demo Acceptance Criteria

The build is complete when this sequence runs cleanly **with networking disabled**:

1. **Clean hit** — a common just-cause notice-period question returns the correct ordinance passage with citation, parent context, link, and corpus date.
2. **Refusal** — an out-of-scope question (e.g. suing for emotional distress) produces an explicit refusal naming the corpus boundary. *This is the most important moment in the demo and must be reliable.*
3. **Fact-specific case** — "client received a 60-day owner move-in notice, but the owner has other vacant units" returns the several interacting provisions with an attorney-referral note, and does **not** attempt to resolve the question.

Case 3 must not produce anything resembling a conclusion. Returning the relevant sources and declining to synthesize is the correct behavior.

---

## 11. Deferred, Not Forgotten

**Temporal versioning.** Counselors occasionally need the law as it stood when a notice was served, not as it stands today. Full historical versioning is out of scope. However, since build artifacts are ~5 MB, **every build should be retained in version control** rather than overwritten. This makes historical reconstruction possible later at near-zero present cost.

**Glossary as standalone asset.** `glossary/aliases.yaml` starts as an English retrieval aid. It is intended to grow into a bilingual English/Tagalog housing terminology bank, vetted by counseling staff. Structure it so a Tagalog column can be added without schema changes.

**Corpus refresh.** Quarterly, or on known ordinance amendment. Must be a single documented command. Document in the README what happens if nobody runs it — the date stamp makes staleness visible, which is the mitigation.

---

## 12. Open Questions

Surface these rather than deciding independently:

1. Do the SF code pages block automated fetching? If so, archive manually and document the manual step in `sources.yaml`.
2. Are Rent Board fact sheets clean HTML or scanned PDFs? Scanned PDFs requiring OCR would materially change §6.2 and should be raised before proceeding.
3. Does Ch. 37 numbering parse cleanly, or are there irregular subsection formats needing special handling?
