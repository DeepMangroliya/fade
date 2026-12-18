# ADR-0012 — Bayesian Knowledge Tracing with forgetting before neural knowledge tracing

- **Date:** 2026-12-17 · **Status:** Accepted (design)
- **Context:** Need per-concept mastery that decays over time (inspired by TASA's forgetting-aware student model).
- **Options:** (1) BKT + exponential forgetting. (2) Deep knowledge tracing / transformer KT. (3) LLM reasoning over memory (MERIT-style).
- **Decision:** Option 1 first.
- **Rationale:** Works with no training data; every number explainable; cheap; easy to property-test.
- **Negative:** Hand-set parameters; ignores relationships between concepts.
- **Revisit when:** Enough attempt data exists to fit parameters or compare a neural model on prediction accuracy.
