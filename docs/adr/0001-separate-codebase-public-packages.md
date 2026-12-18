# ADR-0001 — Separate codebase, public packages only

- **Date:** 2026-12-17 · **Status:** Accepted
- **Context:** The brief required the same infrastructure and stack as the author's professional project in a completely new project.
- **Problem:** The professional project's agent plumbing depends on private, employer-owned packages.
- **Constraints:** No employer code, prompts, data or private packages may be used.
- **Options:** (1) Reuse private packages. (2) Copy code and adapt it. (3) Reuse the public stack and general architectural ideas only.
- **Decision:** Option 3.
- **Rationale:** Clear ownership of everything in the repo; nothing in the project depends on access the author may lose; safe to show publicly.
- **Positive:** Public, shareable repo; every line explainable by its author.
- **Negative:** Guardrails, tracing helpers and agent wiring must be written from scratch.
- **Risks:** Unconscious reproduction of employer specifics — mitigated by writing from this design, not from the old code.
- **Revisit when:** Never for employer code; public packages may be swapped freely.
