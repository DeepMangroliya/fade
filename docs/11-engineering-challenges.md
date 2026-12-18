# 11 — Engineering journal

A dated record of what actually happened. Entries are added when things
happen, never reconstructed later to look better. All entries so far are from
the **research and design stage**: no code has been written, so there are no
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
### J-NNN · YYYY-MM-DD · Title
| Problem | Context | Root cause | Investigation | Alternatives | Decision | Implementation | Validation | Outcome | Learning |
```
