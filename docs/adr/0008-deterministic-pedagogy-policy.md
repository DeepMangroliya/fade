# ADR-0008 — Deterministic pedagogy policy outside the model

- **Date:** 2026-12-17 · **Status:** Accepted (design)
- **Context:** Bastani et al. (PNAS 2025): unrestricted AI help lowered later exam scores by 17%; guardrails largely mitigated it.
- **Problem:** Prompt instructions like "don't give the answer" are easily bypassed.
- **Options:** (1) Prompt-only pedagogy. (2) Refuse all solution help. (3) Code decides the hint level from attempts and mastery; model writes within it; output check blocks leaks.
- **Decision:** Option 3.
- **Rationale:** The rule holds regardless of what the student types; the decision and its reason are logged and testable.
- **Negative:** Thresholds need tuning; rigid ladders can frustrate students; extra latency for the leak check.
- **Risks:** Students game "attempts" — gated by a genuine-attempt check; cumulative leaks across turns (SEC-4).
- **Revisit when:** Measured abandonment at a level is high, or leak rate is already near zero without the check.
