# 12 — Performance, scalability and reliability

**Status:** nothing measured. This doc gives the workload model, targets, the
design choices that support them, and how each will be measured. Treat every
number as a target or an assumption, never a result.

## 1. Workload model (assumption)

A large Ontario college has tens of thousands of students; a first pilot would
be a handful of course sections. Planning cases:

| Case | Active students | Peak concurrent tutor sessions (assumed ~5–10% of active at evening peak) |
|---|---|---|
| Demo | 1–10 | 1–5 |
| Pilot (several sections) | ~500 | ~25–50 |
| Department | ~5,000 | ~250–500 |

Usage peaks before deadlines and exams; plan for bursts, not averages.

## 2. Targets

| Metric | Target | How measured |
|---|---|---|
| Tutor first token (p95) | < 2 s at levels 0–2 | Phoenix span timings + load test |
| Buffered reply (levels 3–4, p95) | < 8 s | same |
| Advisor answer (p95) | < 10 s | same |
| Error rate | < 1% of turns | traces + logs |
| Cost per tutor turn | tracked, budget per course | token counts on spans × price list |

## 3. What drives latency and cost

LLM calls dominate. Per tutor turn: possibly one attempt-check (small model),
one tutor generation (n candidates if reranking is on), sometimes a leak judge.
Best-of-n multiplies generation cost by n — so reranking may be enabled only at
levels where it matters most, decided after measuring.

Levers: prompt caching (static blocks first, [07 §2](07-ai-and-agent-engineering.md)),
smaller models for helpers, answer cache for generic questions, context budget
limits.

## 4. Scalability design

- Stateless FastAPI on Cloud Run → horizontal scaling by instances; concurrency
  per instance tuned for async I/O (SSE connections are mostly waiting).
- Firestore and BigQuery are serverless; hot-document limits avoided by one
  mastery doc per student-concept.
- Valkey sized by corpus: vectors × dimensions × 4 bytes plus text; one course
  is small, many courses need a measured sizing.
- Background jobs batch over BigQuery, not per-student loops against Firestore.

## 5. Reliability patterns

| Pattern | Where |
|---|---|
| Timeouts | LLM calls, BigQuery jobs, Valkey ops — every outbound call has one |
| Retry with backoff | LLM transient errors (once), export jobs |
| Idempotency | Exports `MERGE` on source id; jobs safe to re-run; feedback signals keyed by client-generated id |
| Graceful degradation | Retrieval down → ungrounded answer with notice; memory down → stateless turn ([03 §9](03-system-architecture.md)) |
| Backpressure | Per-user rate limit; per-instance max concurrency; reject with 429 rather than queueing unboundedly |
| Circuit breaker | Around the LLM provider: after repeated failures, fail fast with a clear message for a cool-down period 💡 |
| Provider fallback | Second LLM provider via Pydantic AI 💡 |

## 6. Measured on the local stack (2026-12-18)

MacBook with Apple M2 and 16 GB, macOS; `qwen2.5:3b` and `nomic-embed-text` on Ollama;
Firestore, BigQuery and Cloud Storage emulators; redis-stack. Measured over the real
HTTP/SSE path on 27 concept questions after one warm-up turn
([benchmarks/tutor-2026-12-18.json](benchmarks/tutor-2026-12-18.json)).

| Step | p50 | p95 |
|---|---|---|
| Time to first visible text (server) | 4,745 ms | 7,916 ms |
| Time to first visible text (client) | 4,750 ms | 7,934 ms |
| Retrieval (vector + BM25 in parallel) | 82 ms | 358 ms |
| All context reads in parallel | 83 ms | 361 ms |
| Model: request to first token | 4,689 ms | 7,467 ms |
| Model: request to last token | 10,356 ms | 23,215 ms |
| Whole turn | 10,749 ms | 23,266 ms |

Mean tokens per turn: 862 in, 71 out. Correct practice answers and off-topic
questions skip the model (about 50 ms).

**Where the time goes.** Over 95% of the time to first text is the local model
reading its prompt. Retrieval and the parallel reads add under 100 ms at p50. The
client and server numbers agree within 20 ms, so streaming adds almost nothing.
At the analogy level, and in assessment mode, the whole reply is checked before it
is shown, so the first text arrives when the model finishes. That is the deliberate
price of the leak check (ADR-0008).

**What helped, measured:** the 3B model instead of the 7B (generation 10.5–11.2
against 4.4 tokens/s, J-012); turning the reranker off (retrieval p50 775 → 35 ms,
J-011); a fixed system prompt that the model server reuses from cache (prompt
processing about 186 tok/s cold against about 9,000 tok/s on a repeated prefix);
and parallel context loading.

**Not a production benchmark.** These numbers come from a laptop running a 3B
model locally. Hosted models on cloud infrastructure would behave differently, and
no side-by-side measurement exists, so no comparison is claimed.

## 7. Measurement plan

1. Instrument token counts and timings on every span from milestone 1.
2. Load test the pilot case on staging with a fake model (to test the system)
   and with the real model at small scale (to test real latency).
3. Record results in [10 §4](10-testing-and-evaluation.md) with date and commit.
