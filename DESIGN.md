# Scaffold — design and build plan

*Named after instructional scaffolding: support that is removed as the student masters the material.* A course tutor that teaches instead of answering, remembers
each student, and gets better from instructor feedback — plus an advisor
assistant that spots struggling students early. Built for a college context
(applied, career-focused programs, a large international and ESL student body).

> **Ground rule:** this is a new codebase. It shares only the *tech stack and general
> architectural ideas* of the author's professional work. No employer source, prompts,
> data or private packages are used; everything is built on the public libraries below.

---

## 1. Why this, and the evidence behind it

| Problem a college has | Evidence | What the product does |
|---|---|---|
| Fewer staff, same students (program suspensions at Ontario colleges; ~50% drop in international admissions across Ontario) | CBC, Globe and Mail 2025 | Tutor gives 24/7 course help; advisor assistant multiplies each advisor |
| Students leave in first year (~30% in US data); midterm-based alerts come too late | arXiv 2401.06498; JPSS early-alert studies | Weekly risk scoring from learning-system activity, not midterms |
| Plain chatbots hurt learning (−17% exam when access is removed) | Bastani et al., PNAS 2025 | Hint ladder + answer-leak guard: the tutor never hands over the answer |
| A well-designed tutor can double learning gains | Kestin et al., Scientific Reports 2025 | Tutor grounded in the instructor's own material and solutions |
| AI tutors forget the student between sessions | TASA (arXiv 2511.15163), MERIT (2603.22289) | Per-student mastery model with a forgetting curve |
| Generic models don't teach well; preference training helps | LearnLM (2412.16429), Dinucu-Jianu 2025 (2505.15607), DPO for pedagogy (EMNLP 2024) | Instructor preferences → reward model → DPO-tuned tutor |
| AI is now the #1 campus IT priority, with governance at #7 | EDUCAUSE 2027 Top 10 | Privacy, audit and human approval designed in from day one |

---

## 2. Users and surfaces

Three people, three LLM surfaces on one backend (several surfaces sharing one backend):

| Surface | User | Does |
|---|---|---|
| `tutor` | Student | Socratic help on a course's material; practice questions; remembers mastery |
| `studio` | Instructor | Uploads material and solution keys; reviews explanation cards; ranks tutor answers (the feedback that trains the model) |
| `advisor` | Academic advisor | Plain-English questions over learning analytics; risk list; drafts outreach for approval |

---

## 3. Tech stack (public packages only)

| Concern | Choice |
|---|---|
| Agent framework | `pydantic-ai` (Anthropic + Google providers) |
| Streaming to the browser | AG-UI over SSE (`pydantic_ai.ui`); React frontend (CopilotKit or a thin custom client) |
| Generative UI | A2UI-style JSON views validated with `jsonschema` (practice-question card, hint card, approval card) |
| API | FastAPI + uvicorn, JWT auth |
| Operational store | Firestore (students, sessions, memory, knowledge cards, review queue) |
| Analytics warehouse | BigQuery (learning events, mastery snapshots, risk scores, feedback dataset); BigQuery ML for the risk baseline |
| Cache + vector search | Valkey/Redis + `redisvl` (course-chunk vector index, answer cache) |
| Files | GCS (uploaded slides/labs, sanitized copies) + `pypdf`, `python-docx`, `python-pptx` |
| Embeddings | Vertex AI text embeddings |
| SQL safety | `sqlglot` (parse, allow-list tables, enforce row-level filters) |
| Jobs | `croniter` in-app scheduler (nightly feedback export, weekly risk scoring, card retirement) |
| Tracing | Arize Phoenix via OpenInference (`openinference-instrumentation-pydantic-ai`) |
| Training (offline) | Hugging Face `trl` (reward model + DPO) on a Colab / Vertex GPU; small open model (e.g. Qwen 2.5 7B or Llama 3.1 8B) |
| Quality gates | `ruff`, `mypy`, `import-linter`, `pytest`, golden eval replay |
| Deploy | Docker → Cloud Run |

---

## 4. Architecture

Same four layers, dependencies pointing down only, enforced by `import-linter`:

```
presentation/   FastAPI routes, AG-UI SSE, auth, bootstrap
      ↓
agent/          surfaces (tutor, studio, advisor), turn lifecycle, pedagogy policy,
      ↓         memory logic, knowledge loop, guardrails, prompts
data_access/    Firestore repos, BigQuery client, Valkey/redisvl, GCS, embeddings
      ↓
shared/         Scope, settings, exceptions, tracing, course-pack contract types

courses/        COURSE PACKS (outside the layers, import only shared):
                concept map, learning objectives, solution keys, prompt notes,
                golden eval cases — one pack per course, picked by config
```

Course packs keep everything course-specific as data: adding a
new course is data, not code.

```mermaid
flowchart LR
  S[Student UI] -- AG-UI SSE --> API
  I[Instructor UI] --> API
  A[Advisor UI] -- AG-UI SSE --> API
  API[FastAPI] --> T[tutor surface]
  API --> ST[studio surface]
  API --> AD[advisor surface]
  T --> MEM[(Firestore: memory, mastery)]
  T --> VEC[(Valkey: course chunks + cache)]
  ST --> KQ[(Firestore: knowledge cards, review queue)]
  AD --> BQ[(BigQuery: events, risk, feedback)]
  T -. events .-> BQ
  CRON[Scheduler] --> BQ
  BQ -. preference dataset .-> TRAIN[Offline: reward model + DPO]
  TRAIN -. new model / reranker .-> T
  ALL[All surfaces] -.-> PX[Phoenix traces]
```

---

## 5. The tutor turn, step by step

1. **Intake guardrails** — prompt-injection check, PII redaction, and an
   *integrity check*: if the question matches an active graded assessment in the
   course pack, the tutor switches to "concepts only" mode.
2. **Load context** — student's mastery profile for the concepts in play, the
   last session summary, retrieved course chunks (redisvl), approved knowledge
   cards for those concepts.
3. **Pedagogy policy** (deterministic, not left to the model) — picks a hint
   level from attempts so far and mastery:

   | Level | Tutor may |
   |---|---|
   | 0 | Ask what the student has tried; restate the goal |
   | 1 | Point to the relevant concept / slide |
   | 2 | Give a worked example of a *different* problem |
   | 3 | Give the next step only |
   | 4 | Walk through the solution — only after real attempts, logged for the instructor |

4. **Generate** — the tutor model answers under that level. Optionally generate
   2–4 candidates and pick the best with the reward model (§8).
5. **Output guardrail: answer-leak detector** — compares the reply with the
   solution key (embedding similarity + final-answer match). Too close for the
   current level → regenerate with a stricter instruction.
6. **Persist** — message, hint level, concepts touched, and outcome go to
   Firestore; an event row goes to BigQuery; mastery is updated (§6).

This is the Bastani lesson turned into code: the guardrail is a policy the
system enforces, not a polite request in the prompt.

---

## 6. Memory

Three tiers, each with one job:

| Tier | Holds | Store | Lifetime |
|---|---|---|---|
| Working | Last N turns of the session | in-request | one session |
| Episodic | One summary per session ("struggled with recursion base cases; solved after level-2 hint") | Firestore | course length |
| Student model | Per-concept mastery: `p_mastery`, `last_practiced`, `half_life` | Firestore, snapshot to BigQuery nightly | course length |

**Mastery update.** Start simple and explainable: Bayesian Knowledge Tracing
updates `p_mastery` after each attempt; an exponential forgetting curve decays
it with time since last practice (`p · 2^(−Δt / half_life)`); each successful
recall grows `half_life`. This follows TASA's idea of mastery plus forgetting,
without needing a trained neural model on day one.

**What memory is used for:** choosing the hint level, picking spaced-repetition
practice questions ("you last saw pointers 9 days ago"), and giving the advisor
surface a real signal.

**Privacy:** students can view and delete their memory; nothing is kept past
the retention window set in config.

---

## 7. Knowledge loop (the system learns the course)

When students keep getting stuck on the same thing, the system proposes a fix
and a human approves it:

```
stuck detected ──► draft explanation card ──► instructor review ──► approved card
(≥3 students hit      (LLM, grounded in         (approve / edit /     used by tutor
 level 3+ on one       course material)           reject in studio)    for that concept
 concept in a week)                                                      │
        ▲                                                                ▼
        └──── retire if students who saw it don't do better ◄── effectiveness tracking
```

- **Card lifecycle:** `candidate → approved → retired`, every change logged with
  who and why.
- **Effectiveness:** compare solve rate of students who saw the card vs. those
  at the same mastery who didn't; a weekly job retires cards that don't help.
- **Instructor edits are not wasted:** the edited card is also a preference
  pair (edited = better, draft = worse) for §8.

---

## 8. Feedback loop (RLHF, done honestly)

**Signals collected**

| Signal | From | Becomes |
|---|---|---|
| Pairwise ranking of two tutor replies | Instructor in studio | preference pair (chosen, rejected) |
| Instructor edit of a reply or card | Instructor | preference pair (edit, original) |
| Thumbs up/down | Student | weak label (noisy, used for monitoring) |
| Outcome: solved the next similar problem without help | System | reward for the dialogue |

**Pipeline**

1. Nightly job exports signals from Firestore to a BigQuery `feedback` dataset.
2. Dataset builder: de-duplicate, strip PII, hold out 20% as a fixed eval set.
3. **Stage A — reward model:** train a small reward model on the pairs (TRL
   `RewardTrainer`). At inference, best-of-n reranking picks the highest-scoring
   tutor reply. Cheap, and it improves the hosted model without fine-tuning it.
4. **Stage B — DPO:** fine-tune a 7–8B open model with TRL `DPOTrainer` on the
   same pairs. Serve it as an alternative tutor model behind a config flag.
5. **Gate:** a new model or reranker ships only if it beats the current one on
   the eval set (below).

**Evaluation**

- *Answer-leak rate* (lower is better) on adversarial "just give me the answer"
  prompts.
- *Pedagogy rubric score* — LLM judge plus a human-labelled sample, using a
  published tutoring rubric.
- *Simulated-student solve rate* — LLM-simulated students with a set mastery
  level talk to the tutor; measure whether they solve a fresh problem afterwards
  (the outcome reward used by Dinucu-Jianu 2025).

In short: this is preference learning with a reward model
and DPO, the practical form of RLHF used by LearnLM-style work. It is not full
PPO-based RLHF, and that choice is deliberate, for cost and stability.

---

## 9. Advisor surface (early alert)

**Data.** You won't get real student data, so build a **synthetic learning-system
generator**: weekly logins, submissions, lateness, quiz scores and tutor usage
for ~2,000 fake students, with planted at-risk patterns. Saying this up front
shows you understand privacy law (Ontario FIPPA, PIPEDA).

**Risk scoring.** Weekly job: features per student per week → BigQuery ML
logistic regression baseline, then boosted trees. Re-scored every week because
the research shows risk factors change over the term. Report recall on
at-risk students, not just accuracy.

**Plain-English questions.** "Which first-years in Business slipped this
month?" → retrieve the relevant tables from a schema graph → model writes SQL
→ `sqlglot` parses it, checks tables against an allow-list, injects the
advisor's row-level filter (their program only) → BigQuery runs it under a
byte cap → answer + table view.

**Outreach with approval.** The agent drafts a check-in message; it appears as
an approval card; nothing is sent until the advisor approves. Whether the
student recovered is logged and feeds the next scoring run.

---

## 10. Guardrails, privacy and governance

- Input: prompt injection, PII redaction, academic-integrity mode.
- Output: answer-leak detector, A2UI schema validation, no student data in
  replies to other students.
- Data: least privilege per surface, row-level filters for advisors, retention
  window, student export/delete, no training on student messages without
  consent (instructor edits and rankings are the training data).
- Fairness: check risk scores and tutor quality for ESL vs. non-ESL synthetic
  groups; report the gap.
- Audit: every approval, card change and model promotion is logged.

---

## 11. Repo layout

```
scaffold/
├── src/scaffold/
│   ├── presentation/   api/ (chat, studio, advisor, feedback, health), streaming/, auth/, bootstrap/
│   ├── agent/
│   │   ├── surfaces/   tutor.py, studio.py, advisor.py
│   │   ├── turn/       lifecycle (load context → run → persist)
│   │   ├── pedagogy/   hint_policy.py, leak_detector.py
│   │   ├── memory/     session_summarizer.py, mastery.py
│   │   ├── knowledge/  stuck_detector.py, cards.py, lifecycle.py, effectiveness.py
│   │   ├── feedback/   signals.py, dataset_builder.py
│   │   ├── guardrails/ input.py, output.py
│   │   ├── tools/      search_course.py, get_mastery.py, query_bigquery.py, registry.py
│   │   └── prompts/    one module per surface
│   ├── data_access/    firestore/, bigquery/, cache/, gcs/, embeddings/, schema/
│   └── shared/         scope.py, settings/, exceptions.py, observability/, packs/
├── courses/            intro_python/ (first pack: concept map, objectives, keys, evals)
├── training/           reward_model.py, dpo.py, eval_harness.py, simulated_student.py
├── synthetic/          lms_generator.py
├── web/                React + AG-UI client
├── tests/              mirrors src; tests/conformance for golden evals
├── deploy/             Dockerfile, Cloud Run config
└── pyproject.toml      ruff, mypy, import-linter contracts
```

---

## 12. Build milestones

Each milestone ends in something you can demo.

| # | Milestone | Demo at the end |
|---|---|---|
| 1 | Skeleton: layers, settings, import-linter, CI gates, Phoenix, health route | Green CI, a traced "hello" turn |
| 2 | Course pack + ingestion: upload slides → chunks → redisvl index | Tutor answers grounded in uploaded material |
| 3 | Pedagogy: hint policy + answer-leak detector + integrity mode | "Just give me the answer" gets a hint, not the answer |
| 4 | Memory: session summaries + BKT/forgetting mastery | Come back after a gap; tutor knows what you struggled with |
| 5 | Studio + knowledge loop: stuck detector, cards, review queue | Instructor approves a card; next student gets the better explanation |
| 6 | Feedback capture + reward-model reranking + eval harness | Before/after numbers on the held-out set |
| 7 | DPO fine-tune of an open model, gated by evals | Side-by-side: base vs. DPO tutor |
| 8 | Advisor: synthetic data, weekly risk model, text-to-SQL, approval card | "Who's slipping?" → list → approved outreach |
| 9 | Hardening: fairness report, privacy controls, Cloud Run deploy, load test | Live URL + one-page results sheet |

If time is short, 1–6 + a thin 8 already tells the whole story; DPO (7) is
the stretch goal.

**Keep a build journal from day one** (decision, alternatives, result, numbers),
so the development story is written down as it happens.

---

## 13. Risks

| Risk | Mitigation |
|---|---|
| Scope too big | Milestone order puts a full demo after #6; DPO is a stretch goal |
| No real student data | Synthetic generator + public course material (open textbooks) |
| Too few preference pairs | Bootstrap with LLM-generated pairs judged against the rubric, then add your own rankings; be clear about which is which |
| GPU cost | Reward model on CPU-sized encoder; DPO with LoRA on one Colab/Vertex GPU |
| LLM judge bias | Hand-label a sample; report judge–human agreement |

---

## Sources

- Kestin et al., AI tutoring outperforms in-class active learning — https://pmc.ncbi.nlm.nih.gov/articles/PMC12179260/
- Bastani et al., Generative AI without guardrails can harm learning — https://papers.ssrn.com/abstract=4895486
- TASA — https://arxiv.org/html/2511.15163v1 · MERIT — https://arxiv.org/html/2603.22289v1
- LLM Agents for Education survey — https://arxiv.org/pdf/2503.11733
- LearnLM — https://arxiv.org/html/2412.16429v3
- Dinucu-Jianu et al., teaching problem-solving with online RL — https://arxiv.org/html/2505.15607v2
- DPO for pedagogical alignment — https://aclanthology.org/2024.findings-emnlp.797.pdf
- Dropout prediction timing — https://arxiv.org/html/2401.06498v1
- EDUCAUSE Top 10 — https://www.educause.edu/research-and-publications/research/top-10-it-issues-technologies-and-trends/2026
- Pounce / summer melt — https://www.brookings.edu/articles/freezing-summer-melt-in-its-tracks-increasing-college-enrollment-with-ai/
