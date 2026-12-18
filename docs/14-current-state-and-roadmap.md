# 14 — Current state and roadmap

**Snapshot:** 2026-12-17.

## 1. Current state

| Area | State |
|---|---|
| Research and problem definition | ✅ Done (sources in [research/evidence.md](research/evidence.md); abstracts and summaries, not full papers) |
| Product design | ✅ Done ([`../DESIGN.md`](../DESIGN.md), docs 01–10) |
| Source code | ❌ None |
| Tests | ❌ None |
| Infrastructure | ❌ None |
| Git repository | ❌ Not initialised |
| Measured results | ❌ None |

Every capability is 📐 Designed.

## 2. Roadmap

Ordered by dependency; each milestone ends with a demo and a doc update.

| # | Milestone | Depends on | Exit evidence |
|---|---|---|---|
| M1 | Skeleton: repo, layers, settings, `import-linter`, CI gates, Phoenix, health route | — | CI green; a traced request |
| M2 | Course pack + ingestion + retrieval | M1 | Recall@k on `golden_questions` recorded |
| M3 | Hint policy + leak detector + assessment mode | M2 | Leak and false-block rates recorded |
| M4 | Memory: summaries + mastery | M3 | Mastery property tests pass; consistency test passes |
| M5 | Studio + knowledge-card loop | M4 | Card lifecycle tests; end-to-end approve → used demo |
| M6 | Feedback capture + reward model + best-of-n + eval harness | M5 | Reward-model accuracy and rubric win rate recorded |
| M7 | DPO on an open model (stretch) | M6 | Base vs. DPO comparison recorded |
| M8 | Advisor: synthetic data, risk model, text-to-SQL, approval card | M1 (parallel to M3–M7) | Risk precision/recall; hostile-SQL suite passes |
| M9 | Hardening: fairness report, privacy controls, deploy, load test | all | Live URL; results sheet |

Minimum credible demo: M1–M6 plus a thin M8.

## 3. Open questions

| ID | Question | Blocks |
|---|---|---|
| Q-01 | Which exact tutor model(s)? Decide by a small comparison on the rubric set | M3 |
| Q-02 | Does the managed Valkey offering support the search features `redisvl` needs? If not: Redis Stack on a VM, or Vertex Vector Search | M2 |
| Q-03 | Which open course material for the first pack (license must allow use)? | M2 |
| Q-04 | Streaming vs. leak check: buffer at levels 3–4 only, or sentence-level rolling check everywhere? | M3 |
| Q-05 | In-process scheduler with leases, or Cloud Scheduler hitting endpoints? | M5 |
| Q-06 | Hosted LLM data residency and terms acceptable for student text? | Any pilot |
| Q-07 | Which published tutoring rubric to adopt for the judge? | M6 |
| Q-08 | PII detector choice (Cloud DLP vs. open library) | M4 |
| Q-09 | Frontend: CopilotKit or a thin custom AG-UI client? | M1 |

## 4. Technical debt register

| ID | Item | Opened | Closed |
|---|---|---|---|
| — | *None yet — no code exists* | | |

## 5. Known limitations register

| ID | Limitation | Impact | Mitigation |
|---|---|---|---|
| LIM-1 | All student data is synthetic | Results don't prove real-world value | Label results; propose a consented pilot |
| LIM-2 | Simulated students used for tutor evaluation | May not reflect real student behaviour | Human-rated sample; label as simulated |
| LIM-3 | Card effectiveness is observational | Confounded comparisons | Randomised exposure later, with consent |
| LIM-4 | Single course pack | Generality unproven | Second pack in a different subject after M9 |
| LIM-5 | Research reviewed from abstracts and summaries | Some details may be misread | Read the full papers for the ones cited in the docs |

## 6. Security gaps

See [09 §10](09-security-and-privacy.md) (SEC-1 … SEC-6).

## 7. Future enterprise capabilities (💡 proposed)

LMS integration (D2L Brightspace via LTI), SIS data for the advisor, email or
LMS messaging for approved outreach, multi-tenant (several colleges), CMEK,
outcome-reward training, randomised card trials, French-language support,
accessibility audit.

## 8. Research opportunities

Neural knowledge tracing vs. BKT on the same data; multi-turn preference
training (single-turn pairs may not capture good tutoring across a dialogue,
as Dinucu-Jianu et al. note); measuring cumulative answer leakage across turns.
