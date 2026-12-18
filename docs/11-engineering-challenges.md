# 11 — Engineering journal

A dated record of what actually happened. Entries are added when things
happen, never reconstructed later to look better. All entries so far are from
the **research and design stage** for J-001 to J-008; from J-009 on, entries come from the build. The early entries have no
debugging sessions or performance problems to report yet.

---

### J-001 · 2026-12-17 · Fixing the stack without copying employer work
| | |
|---|---|
| Problem | The brief required the same infrastructure as the author's professional project, but the project must be new |
| Context | Choosing technologies for Scaffold |
| Investigation | Read the professional project's dependency manifest. Its agent plumbing depends on private, employer-owned packages |
| Alternatives | (a) Reuse those packages; (b) copy patterns and code; (c) reuse only the public stack and architectural ideas |
| Decision | (c). Public libraries only; no copied source, prompts or data |
| Outcome | Scaffold must implement its own guardrails, tracing helpers and agent wiring on public `pydantic-ai` — more work, but clean ownership |
| Learning | Separate "what I know how to build" from "what my employer owns" before writing a line. → [ADR-0001](adr/0001-separate-codebase-public-packages.md) |

### J-002 · 2026-12-17 · Grounding the product in sector evidence
| | |
|---|---|
| Problem | Needed a product a college would actually value, not a tech demo |
| Investigation | Web research: Ontario college finances after the international-student cap; college program suspensions; first-year retention and early-alert research; EDUCAUSE Top 10; Georgia State's Pounce trial; faculty AI-grading surveys |
| Findings | Shrinking staff capacity, retention pressure, AI value and governance as top IT priorities |
| Gaps found | No public college AI strategy document was found; no data found on advising wait times or on part-time faculty workload with AI grading. These remain unverified rather than assumed |
| Learning | Record what the research did *not* find, so later claims don't overreach. → [research/evidence.md](research/evidence.md) |

### J-003 · 2026-12-17 · The research that set the core design rule
| | |
|---|---|
| Problem | Should an AI tutor simply answer questions well? |
| Investigation | Kestin et al. (2025): a carefully designed tutor doubled learning gains. Bastani et al. (PNAS 2025): unrestricted GPT-4 raised practice scores but lowered later exam scores by 17%; a guardrailed tutor largely removed the harm |
| Decision | Pedagogy must be enforced by deterministic code (hint ladder + leak check), not prompt wording |
| Learning | The same technology helps or harms depending on the constraints around it. → [ADR-0008](adr/0008-deterministic-pedagogy-policy.md) |

### J-004 · 2026-12-17 · Choosing among five product ideas
| | |
|---|---|
| Alternatives | Socratic tutor; advisor early alert; international-student navigator; rubric feedback assistant; program-health analytics |
| Criteria | Exercises memory, knowledge loop and feedback loop; addresses a documented problem; feasible for one developer |
| Decision | Tutor as the main product + advisor as a second assistant on the same backend |
| Why not the others | Navigator: weak feedback-learning story. Rubric assistant: strong feedback loop but less memory. Program analytics: weakest on memory and preference learning |
| Learning | Choose the scope that demonstrates the required capabilities with the least surface area |

### J-005 · 2026-12-17 · Being honest about "RLHF"
| | |
|---|---|
| Problem | The brief asked for RLHF; full PPO-based RLHF needs large preference datasets, a lot of GPU time, and is unstable |
| Alternatives | Claim RLHF loosely; implement PPO at toy scale; use preference learning (reward-model reranking, then DPO) |
| Decision | Preference learning, named accurately |
| Learning | Accurate terms are worth more than impressive ones. → [ADR-0010](adr/0010-preference-learning-not-full-rlhf.md) |

### J-006 · 2026-12-17 · No access to real student data
| | |
|---|---|
| Problem | The advisor assistant and risk model need learning-activity data; real student records are private and unavailable |
| Decision | Synthetic data generator with planted at-risk patterns; every result labelled "synthetic" |
| Trade-off | Models will look better on synthetic data than they would on real data |
| → | [ADR-0011](adr/0011-synthetic-student-data.md) |

### J-007 · 2026-12-17 · Naming
| | |
|---|---|
| Context | Working title *Socratic Copilot*; author asked for a better name |
| Options | Scaffold, Hintwise, Pathwise |
| Decision | **Scaffold** — instructional scaffolding (support removed as mastery grows) describes the hint ladder and fading mastery model |
| Change | Project folder renamed; design doc updated |

### J-008 · 2026-12-17 · Design-stage tensions found while documenting
Not yet resolved; tracked as open questions in [14](14-current-state-and-roadmap.md).
- **Streaming vs. leak checking** (Q-04): a reply can't be fully checked before
  it has been generated, but streaming sends it as it's generated.
- **Scheduler on scale-to-zero hosting** (Q-05): in-process cron may not run,
  or may run twice.
- **Search support in managed Valkey** (Q-02): `redisvl` vector indexes need
  search capability on the server; must verify before committing.
- **Mastery from free chat** (resolved in design): chat does not update mastery,
  only graded practice does, to avoid inflating it.

---

*Next entries start at milestone 1. Use the template below.*

```
### J-009 · 2026-12-17 · Real slides, broken text
**Context.** The test corpus is MIT OpenCourseWare 6.0001 (Fall 2016), lectures 1–6, CC BY-NC-SA 4.0.
**Problem.** The PDFs use private-use glyphs for bullets and arrows, and Lecture 6's font turns the "ti" ligature into a capital S ("dicSonaries"). Keyword search could not match "dictionaries".
**Decision.** Normalize glyphs for every deck, and repair `[a-z]S[a-z]` only in decks where it appears at least 20 times, so real camelCase names elsewhere stay intact.
**Evidence.** Lecture 6 was flagged and repaired at ingestion; `tests/agent/ingestion/test_normalize.py`.

### J-010 · 2026-12-17 · The BigQuery emulator and a ten-minute hang
**Problem.** The first ingestion hung for 600 s. The emulator answers "dataset already exists" with HTTP 500 instead of 409, and the client library retries 500s until its deadline.
**Decision.** Check for the dataset and tables before creating them.
**Evidence.** Ingestion then took 16 s for 197 pages.

### J-011 · 2026-12-17 · The reranker made retrieval worse
**Hypothesis.** A cross-encoder reranker over fused results would improve precision.
**Measured** (27 golden questions, recall@5 / MRR): vector 0.914 / 0.920; BM25 0.679 / 0.670; equal-weight RRF 0.858 / 0.852; RRF + MiniLM reranker 0.840 / 0.870; RRF + bge-reranker-base 0.821 / 0.791; RRF + jina-turbo 0.784 / 0.793.
**Why.** Slides are short and full of code; the rerankers were trained on web passages. BM25 adds noise from slide titles that repeat across decks.
**Decision.** Keep hybrid search, but weight BM25 at 0.1 and turn reranking off. The final pipeline matches vector recall (0.914) with MRR 0.890, at a p50 of 35 ms instead of 775 ms with the reranker.
**Evidence.** `scripts/eval_retrieval.py`; rows in the `eval_runs` table.

### J-012 · 2026-12-18 · 7B or 3B on a 16 GB laptop
**Problem.** With Docker, the Java Firestore emulator and Phoenix running, under 100 MB of RAM was free. `qwen2.5:7b` generated 4.4 tokens/s and the first token took 10–20 s.
**Measured** (same 722-token prompt, warm): 7B prompt 63 tok/s cold, generation 4.4–4.7 tok/s; 3B prompt 186 tok/s cold, generation 10.5–11.2 tok/s. Repeating a prompt reached about 4,700–9,100 tok/s, which shows the server reuses a cached prefix.
**Decision.** Default to `qwen2.5:3b` locally, with keep-alive so models are not reloaded. The fixed system prompt comes first so its prefix is reused. Hosted models stay available through config for a real deployment.

### J-013 · 2026-12-18 · A small model computes answers wrongly
**Observed.** At the worked-solution level, `qwen2.5:3b` told a student the `while` loop prints 3 (it prints 4), and called a wrong answer "correct".
**Decision.** The model never decides correctness. Answers are graded against the pack's key, and at the worked level the official solution goes into the prompt with "never change its answer". A wrong submission is stated in the prompt as wrong.
**Lesson.** With small models, put facts in code and data, and leave only the wording to the model.

### J-014 · 2026-12-18 · Bugs the tests caught
- **Leak check missed "the output will be 4."** A lookahead meant to skip decimals also skipped values at the end of a sentence. Fixed, with tests for both cases.
- **SQL policy left the main table unfiltered.** sqlglot 30 renamed the FROM key to `from_`, so the program filter reached joined tables but not the FROM table: an advisor could have read every program. The unit test failed, and the fix covers both key names.
- **import-linter was not checking one contract.** The `pydantic_ai` ban needs `include_external_packages = true`; without it the tool refused to run that contract.
- **Shared state across requests.** An early version kept the current student's scope on the shared tutor object, so two students' turns at the same time could mix up. It was replaced with per-turn objects before any test ran concurrently.
- **Browser cleanup crash.** Newer browsers return a Promise from `scrollIntoView`; returning it from a React effect crashed the page. The effect now has a block body.

### J-015 · 2026-12-18 · Running the stack without cloud accounts
**Constraint.** No cloud accounts and no paid API keys.
**Decision.** Use the real Google client libraries against emulators: Firestore (gcloud emulator), BigQuery (goccy emulator), Cloud Storage (fake-gcs-server), redis-stack for vectors, Phoenix for traces, and Ollama for models. The same code points at real services through settings.
**Limits.** The BigQuery emulator has no BQML, so the risk model uses scikit-learn. Its dry run reports bytes approximately, so the byte cap is checked but not representative of real cost.

### J-016 · 2026-12-18 · Measuring leaks honestly
**Problem.** The benchmark's crude regex reported 8 of 30 low-level hint replies "containing the answer". A count like that can be inflated by innocent mentions ("less than 4") or hide real leaks.
**Method.** Re-ran the same 30 turns with every reply saved, and read each flagged reply.
**Findings and changes.** First audit: 1 real leak, a quoted "def" the rule missed. After adding verbs: 2 real leaks ("making it 4", "remains `5`"), because a small model always finds a new verb. So the verb list was replaced with a structural rule: below the worked level, a short answer may not appear as a bare value in prose, or as a code span holding only the answer. Audit: 1 real leak, in a code comment, which is now checked as well.
**Trade-off.** The rule also holds back harmless sentences (14 of 30 turns had one held back). At a low hint level, withholding a sentence costs less than giving the answer away.
**Lesson.** Read the outputs behind a metric before trusting it, and save them so the next change can be checked against the same turns.

### J-NNN · YYYY-MM-DD · Title
| Problem | Context | Root cause | Investigation | Alternatives | Decision | Implementation | Validation | Outcome | Learning |
```
