# ADR-0002 — Four-layer architecture enforced by import-linter

- **Date:** 2026-12-17 · **Status:** Accepted (design)
- **Context:** Three assistants, several background jobs and many external services in one backend.
- **Problem:** Without boundaries, routes grow business logic and business logic grows database calls, making testing and change expensive.
- **Options:** (1) Flat package by feature. (2) Hexagonal (ports and adapters) with Protocols for every dependency. (3) Four layers `presentation → agent → data_access → shared`, enforced by `import-linter`, concrete classes allowed downward.
- **Decision:** Option 3.
- **Rationale:** Enough structure to keep I/O and HTTP out of business logic, enforced mechanically in CI; less ceremony than wrapping every class in a Protocol. The author has run this layout in production.
- **Positive:** Business logic testable with fakes; violations fail CI.
- **Negative:** Some indirection for small features; a constant needed by two layers must move down to `shared`.
- **Risks:** Contracts loosened under deadline pressure — rule: fix the import, don't edit the contract.
- **Revisit when:** The service splits into separate deployables.
