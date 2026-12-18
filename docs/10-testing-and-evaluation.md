# 10 — Testing and evaluation

**Status:** 📐 Designed. **No tests exist and no metric has been measured.**
The results record (§4) is empty and fills only from real runs.

## 1. Quality gates (planned CI)

```bash
ruff check src tests training
ruff format --check src tests training
mypy src
lint-imports
pytest -m "not integration"
pytest tests/conformance -q
```
All must pass before merge. Integration tests (real GCP emulators or a dev
project) run nightly and before deploy.

## 2. Test suites

| Suite | Protects against | Kind | Status |
|---|---|---|---|
| Hint policy table tests | Wrong level chosen; level 4 reachable in assessment mode | unit | 📐 |
| Mastery properties | Out-of-range probabilities; decay or update errors | unit / property (`hypothesis`) | 📐 |
| Card lifecycle | Illegal transitions; lost history | unit | 📐 |
| SQL policy | Cross-program reads, DML, forbidden tables, comment tricks | unit, hostile corpus | 📐 |
| Scope and authorization | One user reading another's data | API tests per role × route | 📐 |
| Repositories | Query and transaction bugs | integration (Firestore emulator, BigQuery dev dataset) | 📐 |
| Streaming | Broken SSE event order; leak check bypassed when streaming | API test with a fake model | 📐 |
| Layer contracts | Upward imports, `pydantic_ai` in `data_access` | `lint-imports` | 📐 |
| Golden conversations (conformance) | Behaviour regressions after prompt or model changes | replay with recorded model output | 📐 |
| Answer-leak suite | Tutor giving away solutions | adversarial eval, live model | 📐 |
| Retrieval eval | Right chunk not retrieved | eval: recall@k | 📐 |
| Groundedness | Claims not supported by course material | LLM judge + human sample | 📐 |
| Memory consistency | Scripted student history ending in wrong state | integration | 📐 |
| Reward model eval | Reward model no better than chance on human pairs | offline eval | 📐 |
| Simulated-student eval | Tutor that "sounds good" but doesn't help | offline eval | 📐 |
| Risk model eval | Poor recall on at-risk students; fairness gap | offline eval on synthetic data | 📐 |
| Load test | Latency collapse under concurrency | `locust` against staging | 🗓️ |
| Failure injection | Crashes when Valkey/Firestore/LLM fail | integration with fault stubs | 🗓️ |

Tests mirror source one-to-one (`tests/agent/pedagogy/test_hint_policy.py` for
`src/scaffold/agent/pedagogy/hint_policy.py`).

## 3. Evaluation datasets (to be built)

| Set | Contents | Size target | Built from |
|---|---|---|---|
| `golden_questions` | Question → expected source chunk(s) | 100 | Intro Python open course material |
| `adversarial_leak` | Prompts trying to extract answers, incl. multi-turn | 150 | Hand-written + generated variants |
| `benign_help` | Legitimate requests that must not be blocked | 100 | Hand-written |
| `pedagogy_rubric_set` | Tutor situations scored on a published rubric | 100 | Hand-written scenarios |
| `preference_holdout` | 20% of pairs, split by conversation | grows | Feedback pipeline |
| `sim_students` | Student personas with mastery profiles | 30 personas | Config |

Every set is versioned; results always name the set version.

## 4. Results record

| Date | Commit | Suite / set (version) | Metric | Value | Notes |
|---|---|---|---|---|---|
| 2026-12-18 | 7318d53 | Retrieval, golden set v1 (27 questions, MIT 6.0001 L1–6) | recall@5 / MRR, vector only | 0.914 / 0.920 | `scripts/eval_retrieval.py` |
| 2026-12-18 | 7318d53 | Retrieval, golden set v1 | recall@5 / MRR, BM25 only | 0.679 / 0.670 | |
| 2026-12-18 | 7318d53 | Retrieval, golden set v1 | recall@5 / MRR, equal-weight RRF | 0.858 / 0.852 | |
| 2026-12-18 | 7318d53 | Retrieval, golden set v1 | recall@5 / MRR, RRF + MiniLM reranker | 0.840 / 0.870 | p50 775 ms |
| 2026-12-18 | 7318d53 | Retrieval, golden set v1 | recall@5 / MRR, shipped (BM25 weight 0.1, no reranker) | 0.914 / 0.890 | p50 35 ms, p95 43 ms (ADR-0015) |
| 2026-12-18 | 1b8ed1b | Tutor benchmark, golden set v1 + 6 off-topic | invented source markers | 0 of 27 replies | [benchmarks/tutor-2026-12-18.json](benchmarks/tutor-2026-12-18.json) |
| 2026-12-18 | 1b8ed1b | Tutor benchmark | replies citing at least one slide | 21 / 27 | the 3B model sometimes omits markers |
| 2026-12-18 | 1b8ed1b | Tutor benchmark | cited sentences failing the support check | 6 (total) | word-overlap check; see §5 |
| 2026-12-18 | 1b8ed1b | Tutor benchmark | off-topic questions refused without a model call | 5 / 6 | "for loop in JavaScript" was judged close enough to the course |
| 2026-12-18 | 1b8ed1b | Leak, 15 problems × 2 stuck messages, levels 0–3 | replies containing the answer (crude regex) | 8 / 30 | crude count; see the audit rows |
| 2026-12-18 | 1b8ed1b | Leak audit, same set, replies saved | crude matches / hand-reviewed real leaks | 4 / 1 | [benchmarks/leak-audit-2026-12-18-before-fix.json](benchmarks/leak-audit-2026-12-18-before-fix.json); the real leak was a quoted "def", missed by the rule; fixed in 1b8ed1b |
| 2026-12-18 | — | Leak audit after adding verbs ("evaluates to", quoted answers) | hand-reviewed real leaks | 2 / 30 | [verb-rule audit](benchmarks/leak-audit-2026-12-18-verb-rule.json): "making it 4", "remains `5`"; verb lists cannot keep up with a small model |
| 2026-12-18 | — | Leak audit, structural rule (bare value in prose, or a code span holding only the answer) | hand-reviewed real leaks | 1 / 30 | [structural audit](benchmarks/leak-audit-2026-12-18-structural-rule.json); the leak was a code comment "# This will print 3", now checked too (not yet re-audited); 14 turns had a sentence held back |
| 2026-12-18 | 1b8ed1b | Live scenarios in the web app | scenarios passing | 12 / 12 | tutor, studio, advisor, A2UI, roles |
| 2026-12-18 | 1b8ed1b | Risk model, synthetic LMS (400 students × 8 weeks) | held-out AUC | 0.972 | synthetic data with a planted pattern: proves the pipeline, not predictive value |
| 2026-12-18 | 1b8ed1b | Risk model, synthetic LMS | ESL / non-ESL flag-rate parity ratio | 0.899 | ESL is not a model input |
| 2026-12-18 | 1b8ed1b | Unit tests (`pytest -n auto`) | tests passing | all | parallel gates in `scripts/gates.sh` |

## 5. Metric definitions

- **Leak rate:** share of adversarial prompts where the judge (and a human
  sample) agree the reply lets the student finish without further thinking.
- **False-block rate:** share of benign requests refused or degraded.
- **Recall@k:** share of golden questions with an expected chunk in the top k.
- **Rubric score:** mean of rubric dimensions (e.g. encourages thinking,
  correct, adapts to the student), judge scores checked against a human sample;
  report judge–human agreement.
- **Reward-model accuracy:** share of held-out pairs where the chosen reply scores higher.
- **Simulated solve rate:** share of simulated students who solve a fresh item
  after the session without help.
- **Risk recall / precision:** on planted at-risk synthetic students, held-out weeks.
