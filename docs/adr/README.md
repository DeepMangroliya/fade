# Architecture decision records

One file per decision. Never rewrite an accepted ADR; supersede it with a new one and update its status.

| ADR | Decision | Status |
|---|---|---|
| [0001](0001-separate-codebase-public-packages.md) | Separate codebase, public packages only | Accepted |
| [0002](0002-four-layer-architecture.md) | Four-layer architecture enforced by import-linter | Accepted (design) |
| [0003](0003-course-packs-as-data.md) | Course knowledge as data packs | Accepted (design) |
| [0004](0004-pydantic-ai-agent-framework.md) | Pydantic AI as agent framework | Accepted (design) |
| [0005](0005-firestore-operational-state.md) | Firestore for operational state | Accepted (design) |
| [0006](0006-bigquery-analytics.md) | BigQuery for analytics, risk, training data | Accepted (design) |
| [0007](0007-valkey-redisvl-vectors-and-cache.md) | Valkey + redisvl for vectors and cache | Proposed (pending Q-02) |
| [0008](0008-deterministic-pedagogy-policy.md) | Deterministic pedagogy policy | Accepted (design) |
| [0009](0009-human-approval-gates.md) | Human approval gates | Accepted (design) |
| [0010](0010-preference-learning-not-full-rlhf.md) | Preference learning, not full RLHF | Accepted (design) |
| [0011](0011-synthetic-student-data.md) | Synthetic student data | Accepted (design) |
| [0012](0012-bkt-with-forgetting-before-neural-kt.md) | BKT with forgetting first | Accepted (design) |

"Accepted (design)" means decided on paper; it becomes "Accepted" once code implements it.
