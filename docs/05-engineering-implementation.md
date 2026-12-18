# 05 — Engineering implementation

**Status:** the build is in `src/scaffold/` and `web/`. Section 1 below is the
implementation record; the rest of this document is the original design, kept for
its reasoning. Where the build departed from the design, section 1 says so. Module and
class names are the *planned* names; they are the contract the first code must
follow, and this doc is updated when the code differs. Sections "Challenges
encountered", "Solutions implemented" and "Final outcome" are empty by
design until work happens — they are filled from the [journal](11-engineering-challenges.md).

Each subsystem uses the same shape: problem → requirements → design → planned
interfaces → lifecycle → errors → security → validation plan → risks → status.
AI internals are in [07](07-ai-and-agent-engineering.md); memory and knowledge
internals in [08](08-memory-and-knowledge-systems.md); storage in [06](06-data-architecture.md).

---


## 1. Implementation record (2026-12-18)

✅ = covered by a passing unit test or live scenario ([10](10-testing-and-evaluation.md)).
🟡 = implemented and exercised by hand, without a dedicated test.

| Subsystem | Status | Where | Notes |
|---|---|---|---|
| Layer contracts (presentation → agent → data_access → shared; packs import only shared) | ✅ | `pyproject.toml` `[tool.importlinter]` | 3 contracts kept. `include_external_packages` had to be switched on before the `pydantic_ai` ban was actually checked (J-014) |
| Settings, Scope, exceptions, tracing helper | ✅ | `shared/` | `Timings.step` records a span and the milliseconds for every step |
| Firestore stores (learning records, cards, feedback, outreach, audit) | ✅ | `data_access/firestore/` | Every student read and write is under `students/{scope.user_id}`; mastery updates are transactional |
| BigQuery warehouse | ✅ | `data_access/bigquery/client.py` | Byte cap on every query; dry-run before advisor SQL |
| Cloud Storage for originals | ✅ | `data_access/storage/client.py` | |
| Vector + BM25 index (redisvl) | ✅ | `data_access/vectors/course_index.py` | One HNSW cosine field and one BM25 text field per chunk |
| Ingestion: extract, normalize, chunk, tag, embed, index | ✅ | `agent/ingestion/` | PDF, PPTX, DOCX, Markdown. 6 lectures (197 pages) became 181 chunks in 16 s |
| Hybrid retrieval (weighted RRF; reranker optional) | ✅ | `agent/retrieval/hybrid_search.py` | Reranking is off by default: it lowered recall here (J-011) |
| Grounding: [S#] mapping, invented-marker removal, support check | ✅ | `agent/retrieval/grounding.py` | |
| Insufficient-evidence path | ✅ | `agent/turn/tutor_turn.py` | No model call when the best similarity is under 0.64 |
| Hint ladder, genuine-attempt check, assessment mode | ✅ | `agent/pedagogy/hint_policy.py` | Decided in code; shown to the student with its reason |
| Answer grading against the pack's key | ✅ | `agent/pedagogy/grading.py` | Correct answers never call the model |
| Leak check (stated answer + similarity to the worked solution) | ✅ | `agent/pedagogy/leak_check.py`, `agent/turn/reply_checker.py` | Sentence-buffered below the analogy level, whole-reply at the analogy level and in assessment mode |
| Mastery: knowledge tracing with forgetting | ✅ | `agent/memory/mastery.py` | |
| Input screening (injection, personal data) | ✅ | `agent/guardrails/screening.py` | Pattern-based; see limitations in [14](14-current-state-and-roadmap.md) |
| Tutor turn: parallel context load, streamed checked reply, background persistence | ✅ | `agent/turn/` | Learning events go to BigQuery after the reply |
| Session summaries | 📐 | — | Not built: the turn reads the latest summary, but nothing writes one yet |
| Studio: stuck concepts, card drafting, approval lifecycle | ✅ | `agent/knowledge/` | Approval with edits becomes a preference pair |
| Comparisons and rankings into preference pairs | 🟡 | `agent/feedback/comparisons.py` | UI and route built; no automated test of a ranking |
| Reward model (Bradley–Terry) with eval gate | ✅ | `agent/feedback/reward_model.py` | Gate counts only real instructor pairs |
| TRL reward-model / DPO training scripts | 📐 | — | Not written; the feature-based reward model stands in (ADR-0010) |
| Advisor risk model + fairness report | ✅ | `agent/advisor/risk_model.py` | scikit-learn, on synthetic data only |
| Advisor natural-language SQL with policy | ✅ | `agent/advisor/sql_policy.py`, `data_questions.py` | |
| Outreach drafts with approval and audit | ✅ | `agent/advisor/outreach.py`, `advisor_service.py` | Nothing is sent |
| A2UI catalog, server-built views, validation | ✅ | `presentation/a2ui/` | ADR-0013 |
| AG-UI SSE stream | ✅ | `presentation/streaming/tutor_stream.py` | |
| Local demo sign-in (JWT) and role checks | ✅ | `presentation/auth/tokens.py` | Issuing is refused unless `env=local` |
| Web app (tutor, studio, advisor, live tests) | ✅ | `web/` | 12 live scenarios |
| Scheduler for background jobs | 📐 | — | Retraining runs from buttons and routes, not a schedule |

## 1. Tutor and the hint ladder

**Business problem.** Students need help outside class hours, but unrestricted
AI lowers learning (Bastani et al., 2025).
**Engineering problem.** Make "teach, don't tell" a property the system
guarantees, not a hope expressed in a prompt.
**Requirements.** FR-T1, FR-T2, FR-T3, FR-T6, NFR-1.

**Design.** The turn is ordinary code around one model run. Before the model
runs, `HintPolicy` picks a level from facts; the model is told the level; after
it runs, `LeakDetector` checks the reply against the solution key.

| Level | Allowed content | Entry condition (initial values, to be tuned) |
|---|---|---|
| 0 | Ask what was tried; restate the goal | First message on a problem |
| 1 | Point to the concept / source slide | ≥1 attempt, or mastery < 0.4 |
| 2 | Worked example of a *different* problem | ≥2 attempts |
| 3 | Next step only | ≥3 attempts and attempts show effort (not "idk") |
| 4 | Full walkthrough | ≥4 genuine attempts; logged for the instructor; never in assessment mode |

**Planned interfaces.**
```python
# agent/pedagogy/hint_policy.py
@dataclass(frozen=True)
class HintDecision:
    level: int               # 0..4
    mode: Literal["normal", "concept_only"]
    reason: str              # logged; shown to instructor in studio

def choose_hint_level(attempts: Sequence[Attempt], mastery: float, mode: str) -> HintDecision: ...

# agent/pedagogy/leak_detector.py
def check_leak(reply: str, key: SolutionKey, level: int) -> LeakVerdict: ...  # ok | leak | unsure
```
`agent/surfaces/tutor.py::build_tutor_agent(...)` wires the model, tools
(`search_course`, `get_mastery`) and an instructions callback that renders the
level into the prompt.

**Lifecycle.** See the sequence in [03 §5](03-system-architecture.md).

**Errors.** Leak verdict `unsure` fails closed (regenerate one level lower);
after two failed regenerations the tutor sends a safe fallback ("Let's look at
the concept first…") and logs it.

**Security.** Assessment calendar in the course pack drives concept-only mode;
students cannot set their own level; the level is never taken from user text.

**Validation plan.** Unit tests for every policy branch (table-driven); an
adversarial set of "just give me the answer" prompts measuring leak rate;
golden conversations replayed in CI ([10](10-testing-and-evaluation.md)).

**Risks.** Students game attempts by sending junk → "genuine attempt"
classification (a small classifier call) gates levels 3–4. Too strict a ladder
frustrates students → track abandonment per level and tune thresholds.

**Rejected alternatives.** Prompt-only pedagogy (no guarantee; the PNAS result
shows the cost of a crutch); refusing all solution help (frustrating, and
level 4 exists because real tutors do walk through solutions eventually).

---

## 2. Course ingestion and retrieval

**Problem.** Answers must come from *this instructor's* material (FR-T1, FR-S1).
**Design.** Upload → GCS original → sanitize and extract text (`pypdf`,
`python-docx`, `python-pptx`) → chunk by slide / heading (target ~300–500
tokens, with the slide or page reference kept) → embed (Vertex) → write to a
redisvl index per course. Retrieval: top-k vector search filtered by
`course_id`, then optional rerank; chunks carry their source reference so the
tutor can cite "Week 3, slide 12".

**Planned modules.** `data_access/gcs/store.py`, `agent/attachments/extract.py`,
`agent/knowledge/ingest.py`, `data_access/cache/vector_index.py`,
`agent/tools/search_course.py` (`make_search_course`).

**Errors.** Unparseable file → rejected with a reason shown to the instructor;
partial extraction flagged in studio.
**Security.** Size and type limits; XML entity protection; index filtered by
`course_id` from `Scope`, never from model-supplied arguments.
**Validation.** Retrieval eval: for each golden question, is the right chunk in
top-k (recall@k)? Recorded in [10](10-testing-and-evaluation.md).
**Risks.** Diagrams and code screenshots lose meaning as text; slides with
little text retrieve poorly — measure and consider image captioning later.

---

## 3. Student memory and mastery

**Problem.** A tutor that forgets cannot adapt (FR-T4, FR-T5, FR-T7).
**Design summary.** Three tiers: working window, session summaries, per-concept
mastery with forgetting. Full detail and formulas in [08 §2–4](08-memory-and-knowledge-systems.md).
**Planned modules.** `agent/memory/session_summarizer.py`, `agent/memory/mastery.py`
(pure functions), `data_access/firestore/memory_repo.py`.
**Validation.** Property tests on the mastery update (bounded 0–1, monotone in
correctness, decays with time); a consistency test that replays a scripted
student history and checks final state.

---

## 4. Instructor studio and knowledge approval

**Problem.** Instructors must control what the tutor teaches (FR-S2–S4).
**Design.** Review queue backed by Firestore; each card shows the concept, the
student difficulty that triggered it (anonymised), the draft, and its sources.
Actions: approve, edit-then-approve, reject (with reason). All actions audited.
**Planned modules.** `presentation/api/studio.py`, `agent/surfaces/studio.py`,
`agent/knowledge/cards.py`, `agent/knowledge/lifecycle.py`, `agent/knowledge/review.py`.
**Security.** Only instructors of that course; student identities hidden in
card evidence.
**Validation.** Lifecycle state-machine tests (no illegal transitions); API
tests for authorization.

---

## 5. Knowledge improvement loop

Stuck detection → draft card → approval → effectiveness tracking → retirement.
Detail in [08 §5](08-memory-and-knowledge-systems.md).
**Planned modules.** `agent/knowledge/stuck_detector.py`, `agent/knowledge/effectiveness.py`,
scheduled jobs registered in `agent/registration.py`.

---

## 6. Feedback and preference collection

**Problem.** Improving the tutor needs labelled examples of better and worse
teaching (FR-L3).
**Design.** Four signal types (instructor pairwise ranking, instructor edit,
student thumbs, outcome). Pairs stored in Firestore, exported nightly to
BigQuery. Detail in [07 §9](07-ai-and-agent-engineering.md), schema in [06](06-data-architecture.md).
**Planned modules.** `presentation/api/feedback.py`, `agent/feedback/signals.py`,
`training/dataset_builder.py`.
**Security.** Student messages inside pairs are PII-redacted before export;
training uses only data with a consent flag.

---

## 7. Reward model and DPO (offline)

**Status:** 📐 Designed; DPO is a stretch goal.
**Design.** Stage A: reward model trained on pairs, used for best-of-n
reranking online. Stage B: DPO with LoRA on a 7–8B open model, served behind a
config flag. Promotion only through the evaluation gate. Detail in
[07 §9–10](07-ai-and-agent-engineering.md); decision in [ADR-0010](adr/0010-preference-learning-not-full-rlhf.md).
**Planned modules.** `training/reward_model.py`, `training/dpo.py`,
`training/eval_harness.py`, `training/simulated_student.py`.

---

## 8. Advisor assistant and early alert

**Problem.** Advisors learn too late who is struggling (FR-A1–A4).
**Design.**
1. `synthetic/lms_generator.py` produces weekly activity for ~2,000 synthetic
   students with planted at-risk patterns ([ADR-0011](adr/0011-synthetic-student-data.md)).
2. Weekly job builds features per student-week and scores risk with a BigQuery
   ML model (logistic regression baseline, then boosted trees).
3. Advisor chat: text-to-SQL over an allow-listed schema (see §9).
4. Outreach: the agent drafts a message as an approval card; on approval it is
   *recorded* as sent (no email integration in v1); recovery logged later.

**Validation.** Risk model reported as precision and recall on planted
at-risk students, on a held-out set of synthetic weeks; fairness gap across
ESL flag.
**Risks.** Synthetic data makes the model look better than it would on real
data — every result is labelled "synthetic" and not presented as a real-world
claim.

---

## 9. Natural-language analytics and SQL validation

**Problem.** Advisors ask questions in plain English; generated SQL must never
read data outside the advisor's programs or cost too much.
**Design.** Schema slice retrieval (only relevant tables shown to the model) →
model writes SQL → `sqlglot` parse → reject anything but a single `SELECT` →
check every table against an allow-list → inject `WHERE program_id IN (...)`
from `Scope` on each student-bearing table → BigQuery dry run for byte estimate
→ run with `maximum_bytes_billed`.
**Planned modules.** `data_access/schema/graph.py`, `agent/tools/query_bigquery.py`
(`make_query_bigquery`), `agent/guardrails/sql_policy.py`.
**Errors.** Fixable problems (unknown column, policy violation, byte cap) →
`ModelRetry` with the reason; backend faults → `ToolBackendError`.
**Validation.** A test set of hostile SQL (other programs, `DELETE`, nested
subqueries reading forbidden tables, comments hiding clauses) must all be
rejected or rewritten.

---

## 10. Agent orchestration

Three surfaces, one `TurnService` with `load_context()` / `run()` / `persist()`.
Routes stay thin: parse, build `Scope`, call the service, stream. Orchestration
is plain Python — no multi-agent framework — because each turn is one model
run plus deterministic steps. Small helper model calls (genuine-attempt check,
summarizer, card drafter) are separate surfaces with their own trace names.

## 11. Streaming

AG-UI events over SSE via Pydantic AI's adapter. Leak-check interaction with
streaming is described in [03 §5](03-system-architecture.md); open question Q-04.

## 12. Caching

Answer cache keyed by `(course_id, concept_id, hint_level, normalized_question_hash)`,
disabled in assessment mode and for personalised replies. Cache value never
contains student-specific text. See [06 §4](06-data-architecture.md).

## 13. Observability and evaluation

Every turn is one trace: guardrail spans, policy decision (level and reason as
attributes), retrieval, model call, leak check, persistence. Evaluation suites
in [10](10-testing-and-evaluation.md).
