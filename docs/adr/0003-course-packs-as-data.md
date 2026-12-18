# ADR-0003 — Course knowledge as data packs

- **Date:** 2026-12-17 · **Status:** Accepted (design)
- **Context:** Each course has its own concepts, objectives, solution keys, assessment calendar and eval cases.
- **Problem:** Course specifics scattered through code make each new course a code change.
- **Options:** (1) Course specifics in code. (2) Everything in Firestore, edited in the UI. (3) Versioned packs in the repo (`courses/<pack>/`) importing only `shared`, mirrored to Firestore at deploy.
- **Decision:** Option 3 for v1.
- **Rationale:** Reviewed and versioned like code, testable (golden evals live with the pack), no admin UI needed yet.
- **Negative:** Instructors can't edit packs without a developer.
- **Revisit when:** More than a few courses, or instructors need self-service — move pack editing into studio.
