# ADR-0009 — Human approval for knowledge, outreach and model changes

- **Date:** 2026-12-17 · **Status:** Accepted (design)
- **Context:** The system can propose explanations for a whole course, draft messages to students, and produce new models.
- **Options:** (1) Fully automatic. (2) Automatic with after-the-fact review. (3) Human approval before effect.
- **Decision:** Option 3 for knowledge cards (instructor), outreach (advisor), model promotion (maintainer after eval gate).
- **Rationale:** In education the instructor and advisor are accountable for what students receive; approvals are also training signal.
- **Negative:** Loop speed depends on staff time; if nobody reviews, nothing improves.
- **Mitigations:** Small, focused queues; weekly digest; synthetic bootstrap for preference data.
- **Revisit when:** Measured approval rate for a card type is consistently very high — consider auto-publish with review.
