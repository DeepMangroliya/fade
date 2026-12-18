# 02 — Requirements and product vision

**Status:** requirements are 📐 Designed. None is implemented. IDs are stable;
later docs and tests reference them.

## 1. Vision

Give every student a tutor that teaches the way a good instructor would, give
instructors control over what it teaches, and give advisors early warning —
without increasing staff workload or exposing student data.

## 2. Stakeholders

| Stakeholder | Interest | Primary concern |
|---|---|---|
| Student | Help when stuck, at any hour | Being judged; privacy; getting real help, not a lecture |
| Instructor | Fewer repeated questions; insight into where the class struggles | Academic integrity; control over content; time cost of reviewing |
| Academic advisor | Reach struggling students earlier | Too many false alarms; workload |
| College administration | Retention, cost, reputation | Privacy compliance; vendor and model risk |
| College IT / privacy office | Safe operation | Data location, access control, auditability |

## 3. Functional requirements

### Tutor
| ID | Requirement |
|---|---|
| FR-T1 | Answer student questions grounded in the instructor's uploaded material, with references to the source slide or page |
| FR-T2 | Choose a hint level (0–4) from attempts and mastery; never give a full solution below level 4 |
| FR-T3 | Refuse to solve items that belong to an active graded assessment; switch to concept-only help |
| FR-T4 | Remember per-concept mastery across sessions and use it to choose hints and practice |
| FR-T5 | Offer spaced-repetition practice for concepts whose mastery has decayed |
| FR-T6 | Stream replies token by token |
| FR-T7 | Let students view and delete their stored memory |

### Studio
| ID | Requirement |
|---|---|
| FR-S1 | Upload course material (PDF, DOCX, PPTX) and solution keys; index them for retrieval |
| FR-S2 | Show a review queue of system-proposed explanation cards; approve, edit or reject each |
| FR-S3 | Show two tutor replies side by side for ranking |
| FR-S4 | Show where the class is stuck (concepts with high hint levels) |

### Advisor
| ID | Requirement |
|---|---|
| FR-A1 | Weekly risk score per student from learning activity |
| FR-A2 | Answer plain-English questions about learning activity, limited to the advisor's own programs |
| FR-A3 | Draft a check-in message; send nothing without explicit advisor approval |
| FR-A4 | Record whether a contacted student recovered |

### Platform loops
| ID | Requirement |
|---|---|
| FR-L1 | Detect concepts where several students get stuck and propose an explanation card |
| FR-L2 | Retire approved cards that do not improve outcomes |
| FR-L3 | Collect instructor rankings and edits as preference pairs |
| FR-L4 | Train a reward model and, as a stretch goal, a DPO-tuned tutor; promote a model only if it beats the current one on a held-out set |

## 4. Non-functional requirements

Targets are design intentions, not measurements ([12](12-performance-and-scalability.md)).

| ID | Area | Requirement |
|---|---|---|
| NFR-1 | Latency | Tutor first token in under 2 s at the 95th percentile (target) |
| NFR-2 | Availability | Tutor degrades gracefully if retrieval or memory is down (answers with a notice rather than failing) |
| NFR-3 | Privacy | Student data never leaves the configured GCP region; no student messages used for training without consent |
| NFR-4 | Isolation | A student sees only their own data; an instructor only their courses; an advisor only their programs |
| NFR-5 | Auditability | Every approval, card change, outreach and model promotion is logged with actor and time |
| NFR-6 | Maintainability | Four-layer architecture enforced by `import-linter`; all CI gates green before merge |
| NFR-7 | Observability | Every LLM call and tool call traced in Phoenix |
| NFR-8 | Cost | Cost per tutor turn tracked; a budget limit per course is configurable |
| NFR-9 | Accessibility | Web client meets WCAG 2.1 AA (target) |
| NFR-10 | Fairness | Tutor quality and risk scores compared for ESL and non-ESL groups and the gap reported |

## 5. Scope

**In scope (first version):** one course pack (introductory Python), the three
assistants, the three loops, synthetic student data, single-region GCP deploy.

**Out of scope:** real student records; integration with the college LMS
(D2L Brightspace) or student information system; grading; proctoring;
mobile apps; multi-region; full PPO-based RLHF.

## 6. Assumptions and constraints

| Type | Item | Consequence |
|---|---|---|
| Constraint | Stack fixed to match the author's professional work | Technology choices justified on fit, not open selection ([ADR-0001](adr/0001-separate-codebase-public-packages.md)) |
| Constraint | No employer code or private packages | Agent plumbing written on public `pydantic-ai` |
| Constraint | No access to real student data | Synthetic data generator ([ADR-0011](adr/0011-synthetic-student-data.md)) |
| Constraint | Single developer, short timeline | Milestone order front-loads a full demo ([14](14-current-state-and-roadmap.md)) |
| Constraint | Limited GPU budget | Reward model small; DPO with LoRA on one GPU; DPO is a stretch goal |
| Assumption | Instructors will spend a few minutes a week reviewing cards and rankings | If false, the feedback loop starves; mitigated by synthetic bootstrap pairs (see [07 §9](07-ai-and-agent-engineering.md)) |
| Assumption | Hosted LLM API (Anthropic or Google) is allowed for course content | Needs confirmation by a college privacy office before any real pilot |

## 7. Success criteria for the first version

Each criterion is measurable; none has been measured yet.

1. Answer-leak rate on an adversarial prompt set below a threshold set in [10](10-testing-and-evaluation.md).
2. Reward-model reranking beats the plain tutor on the held-out pedagogy rubric.
3. Simulated students solve more fresh problems after a session with the tutor than without.
4. Risk model recall on planted at-risk synthetic students reported with its precision.
5. A full demo path runs end to end on a deployed URL.
