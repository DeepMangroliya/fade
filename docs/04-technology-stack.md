# 04 — Technology stack

**Status (2026-12-18):** integrated and running locally against emulators; see
[05 §1](05-engineering-implementation.md). The original note follows. No
`pyproject.toml` exists yet.

**How these were chosen.** The brief fixed the stack to match the author's
professional project ([ADR-0001](adr/0001-separate-codebase-public-packages.md)).
So for each item this doc answers: does it actually fit Scaffold's job, what
does it own, what would we have picked otherwise, and what can go wrong. Where
the stack constraint, rather than a comparison, is the main reason, it says so.

## Summary

| Technology | Owns | Status |
|---|---|---|
| Python 3.11+, `pyproject.toml` | Language, packaging | 📐 |
| FastAPI + uvicorn | HTTP API, request validation | 📐 |
| Pydantic / pydantic-settings | Data models, config | 📐 |
| Pydantic AI | Agents, tool calling, structured output | 📐 |
| AG-UI over SSE | Streaming events to the browser | 📐 |
| A2UI-style JSON views + `jsonschema` | Structured cards in chat (hint, practice, approval) | 📐 |
| Firestore | Operational state | 📐 |
| BigQuery (+ BigQuery ML) | Analytics, risk model, feedback dataset | 📐 |
| Valkey + `redisvl` | Vector search over course chunks, answer cache, leases | 📐 |
| Cloud Storage | Uploaded and sanitized files | 📐 |
| Vertex AI embeddings | Text embeddings | 📐 |
| `sqlglot` | SQL parsing and rewriting for safety | 📐 |
| `croniter` | Background job schedules | 📐 |
| Phoenix + OpenInference | Traces of LLM and tool calls | 📐 |
| Hugging Face TRL (+ PEFT) | Reward model, DPO | 📐 |
| ruff, mypy, import-linter, pytest | Quality gates | 📐 |
| Docker, Cloud Run | Packaging, hosting | 📐 |

---

## Python and packaging
- **Why:** the ML ecosystem (TRL, transformers) and the agent framework are Python; one language across online service and offline training.
- **Configuration:** a single `pyproject.toml` with `[project.optional-dependencies]` groups: `dev`, `training` (heavy GPU deps kept out of the service image).
- **Risk:** dependency drift; pin `ruff` and `mypy` exactly so CI results don't change between machines.

## FastAPI
- **Owns:** routes, request parsing, dependency injection of the resource container, error-to-status mapping.
- **Why it fits:** async (SSE streaming and concurrent I/O), Pydantic-native validation, OpenAPI for free.
- **Alternatives:** Flask (sync by default, weaker typing), Django (heavier than needed; ORM unused with Firestore).
- **Risk:** long-lived SSE connections hold worker resources; set timeouts ([12](12-performance-and-scalability.md)).

## Pydantic AI
- **Owns:** each assistant's model wiring, tools, instructions and typed output.
- **Why it fits:** typed tools and outputs (the leak detector and SQL validator consume structured results); `ModelRetry` lets a tool tell the model to fix its own mistake; provider-agnostic (Anthropic and Google behind one interface); built-in AG-UI adapter; OpenInference instrumentation exists.
- **Alternatives:** LangGraph (explicit state-graph orchestration, larger API surface); LlamaIndex (retrieval-centric); raw provider SDKs (more plumbing). Scaffold's control flow is mostly deterministic code around a single model call, so a graph framework adds little. Honest note: the stack constraint is the primary reason; LangGraph was not prototyped. See [ADR-0004](adr/0004-pydantic-ai-agent-framework.md).
- **Risk:** framework still evolving; pin a major version.

## AG-UI over SSE
- **Owns:** the event protocol between backend and web client (text deltas, tool status, custom view events).
- **Why:** standard protocol with existing client libraries; SSE is one-way, simple, works through proxies.
- **Alternative:** WebSockets (two-way, but more connection management for no benefit here).
- **Risk:** buffering proxies break streaming; Cloud Run supports streaming responses but timeouts must be set.

## Firestore
- **Owns:** students, sessions, messages, summaries, mastery, knowledge cards, review queue, feedback signals, audit log, job leases.
- **Why it fits:** document-shaped, per-user access patterns; serverless, no capacity planning; real-time listeners available for the studio queue.
- **Alternatives:** Cloud SQL Postgres (strong relational model and joins, but needs instance management; pgvector would also cover vectors); MongoDB Atlas (outside GCP). See [ADR-0005](adr/0005-firestore-operational-state.md).
- **Limits:** no joins; queries need composite indexes; per-document write rate limits (a single hot document can't take many writes per second) — so per-concept mastery is one document per student-concept, not one big document.

## BigQuery (+ BigQuery ML)
- **Owns:** learning-event table, mastery snapshots, weekly features, risk scores, feedback/preference dataset, eval results.
- **Why it fits:** analytical scans over all students, cheap storage, SQL the advisor's text-to-SQL can target, BigQuery ML for a logistic-regression / boosted-tree baseline without moving data.
- **Alternatives:** Postgres for analytics (fine at this size, but loses the separation between transactional and analytical work); a notebook + scikit-learn (no serving path). See [ADR-0006](adr/0006-bigquery-analytics.md).
- **Risk:** cost from careless scans — every query runs with `maximum_bytes_billed` and a dry run first; tables partitioned by date and clustered by course.

## Valkey + redisvl
- **Owns:** vector index of course chunks; cache of repeated answers keyed by course and normalized question; job leases (alternative to Firestore leases).
- **Why it fits:** one fast store for vectors and cache; `redisvl` gives vector indexes and a semantic cache on Redis-compatible servers; matches the existing stack.
- **Alternatives:** Vertex AI Vector Search (managed, scales further, higher minimum cost); pgvector (if Postgres were chosen). See [ADR-0007](adr/0007-valkey-redisvl-vectors-and-cache.md).
- **Risks:** in-memory cost grows with corpus size; whether the managed Valkey in use supports the search module that `redisvl` needs must be verified (open question Q-02). Semantic caching in a tutor is risky — two students at different hint levels must not get the same cached answer, so the cache key includes the hint level and is off in assessment mode.

## Cloud Storage
- **Owns:** original uploads and sanitized copies (text extracted, macros and embedded objects dropped).
- **Libraries:** `pypdf`, `python-docx`, `python-pptx`, `defusedxml` (blocks XML entity attacks), `pillow` for images.
- **Risk:** malicious files; size limits and type sniffing at upload.

## Vertex AI embeddings
- **Owns:** embedding course chunks and queries; also used by the leak detector for similarity.
- **Alternative:** open embedding model self-hosted (no API dependency, more ops).
- **Risk:** changing the embedding model requires re-indexing; store model name with each vector.

## sqlglot
- **Owns:** parsing advisor SQL, checking table allow-list, rejecting non-SELECT, injecting row-level filters.
- **Why:** checking SQL with regular expressions is unreliable; a parser sees the real structure.

## Phoenix + OpenInference
- **Owns:** traces for every model call, tool call and turn; the place to debug "why did the tutor say that?".
- **Alternative:** Langfuse, Datadog LLM Observability (paid), plain OpenTelemetry to Cloud Trace (no LLM-aware views).
- **Risk:** traces contain student text — Phoenix must run inside the project boundary, with retention set ([09](09-security-and-privacy.md)).

## Hugging Face TRL (+ PEFT/LoRA)
- **Owns:** offline training of the reward model (`RewardTrainer`) and DPO (`DPOTrainer`).
- **Why:** the standard open library for preference training; LoRA keeps DPO on one GPU.
- **Alternatives:** OpenRLHF (aimed at larger PPO setups); a hosted fine-tuning API (simpler, less control, and data leaves the project).
- **Risk:** GPU cost and time; small preference datasets overfit — hold out 20% and track eval loss.

## Quality tools
`ruff` (lint + format), `mypy` (types), `import-linter` (layer contracts),
`pytest` (+ `pytest-asyncio`), and a golden-eval replay suite. Detail in [10](10-testing-and-evaluation.md).

## Docker and Cloud Run
- **Why:** stateless container, scale to zero, request-based pricing, streaming support.
- **Alternatives:** GKE (more control, more ops), App Engine (less flexible).
- **Risk:** cold starts add latency to the first request; set a minimum instance count during demos.
