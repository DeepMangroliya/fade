# 09 — Security, privacy and enterprise readiness

**Status:** 📐 Designed. No control below is implemented or tested. **Scaffold
makes no compliance claim.** The legal notes are orientation for a future
conversation with a college privacy office, not legal advice, and items marked
*verify* have not been confirmed.

## 1. Threat model (summary)

| Asset | Threat | Main controls |
|---|---|---|
| Student messages, mastery, risk scores | Exposure to other students, staff outside scope, or the internet | Auth + role checks + `Scope` filters; region pinning; encryption |
| Solution keys, assessment items | Extraction by students through the tutor | Leak detector, assessment mode, keys never put in prompts verbatim at levels < 4 |
| Advisor analytics | SQL reading other programs, costly scans | `sqlglot` policy, views, row filters, byte caps |
| Course content | Prompt injection planted in uploaded material | Chunks treated as data; injection screening on ingestion and on input |
| Model behaviour | Poisoned feedback skewing training | Only instructor signals train; review of outliers; eval gate |
| Service | Abuse, cost blow-up | Rate limits, per-course budget, auth on every route |

## 2. Authentication and authorization

- **Authentication:** OIDC sign-in via the college identity provider in a real
  pilot (Microsoft Entra ID is common in Ontario colleges — *verify for the
  target college*); in the demo, a local issuer with test accounts. Backend
  verifies JWT signature, issuer, audience and expiry on every request.
- **Roles:** `student`, `instructor`, `advisor`, `admin`, taken from verified
  claims, never from the request body.
- **Scope:** built once at the route: `Scope(user_id, role, course_ids | program_ids)`.
  Every repository method takes a `Scope` and filters by it; there are no
  unscoped read methods.

| Action | student | instructor | advisor | admin |
|---|:--:|:--:|:--:|:--:|
| Chat with tutor (own enrolment) | ✅ | ✅ (preview) | ❌ | ❌ |
| View own memory / delete it | ✅ | ❌ | ❌ | ❌ |
| Upload material, review cards, rank replies | ❌ | ✅ own courses | ❌ | ❌ |
| Advisor chat, risk list, outreach | ❌ | ❌ | ✅ own programs | ❌ |
| Promote model, view audit | ❌ | ❌ | ❌ | ✅ |

## 3. Isolation

Course isolation (vector index filtered by `course_id` from `Scope`; cache keys
include course), student isolation (Firestore subtree per student; security
rules deny client access entirely — only the backend service account reads
Firestore), program isolation for advisors (row filters in SQL views).

## 4. Personal information

- **Minimization:** no student number, email or birthdate needed for tutoring;
  display name only.
- **Redaction:** messages pass a PII detector before being stored in exported
  datasets and before training.
- **Training consent:** student text enters training data only with explicit
  consent; instructor rankings and edits are the main training source.
- **Region:** all storage in a Canadian GCP region (`northamerica-northeast2`,
  Toronto, or `northeast1`, Montréal). Whether the hosted LLM provider processes
  data in Canada, and whether that is acceptable, is open question Q-06.

## 5. Ontario and Canadian context (orientation, *verify* all)

| Instrument | Relevance |
|---|---|
| Ontario *Freedom of Information and Protection of Privacy Act* (FIPPA) | Ontario public colleges are institutions under FIPPA; it governs collection, use, disclosure and retention of personal information. A pilot would need a privacy impact assessment and a notice of collection |
| Ontario *Strengthening Cyber Security and Building Trust in the Public Sector Act, 2024* (Bill 194) | Adds cybersecurity and AI-use obligations for public sector entities and amends FIPPA (e.g. privacy breach reporting). Which obligations apply to colleges, and when, depends on regulations — *verify* |
| PIPEDA (federal) | Generally applies to commercial activity, not a public college's core educational activities; would matter if Scaffold were run by a private vendor — *verify* |
| College policies | Academic integrity policy, acceptable AI-use guidance, records retention schedule — all would shape assessment mode and retention values |

## 6. Secrets and encryption

- Secrets in Google Secret Manager; workload identity for GCP services; no keys
  in the repo or image. `.gitignore` covers `*.json` credentials and `.env`.
- TLS for all traffic (Cloud Run managed certificates). GCP encrypts data at
  rest by default; customer-managed keys (CMEK) are an option if required.

## 7. Input, injection and tool safety

- Request bodies validated by Pydantic; size limits on messages and uploads.
- Prompt injection: input screening; retrieved chunks wrapped and labelled as
  untrusted content; tools take identifiers from `Scope`, not from model
  arguments; the tutor has **no write tools** at all.
- SQL: single `SELECT` only, allow-listed views, injected row filters, dry run,
  byte cap, read-only service account for the advisor's BigQuery access.
- Agent tool permissions per surface:

| Surface | Tools |
|---|---|
| tutor | `search_course`, `get_mastery` (own), `create_practice_view` |
| studio | `draft_card`, `list_stuck_concepts` (own courses) |
| advisor | `query_bigquery` (views), `draft_outreach` (needs approval) |

## 8. Audit, retention, abuse

- Append-only `audit` collection for approvals, card changes, outreach, model
  promotions, data deletions; the app role cannot update or delete audit docs.
- Retention defaults in [06 §7](06-data-architecture.md) — placeholders until a
  records schedule is confirmed.
- Rate limits per user in Valkey; per-course monthly token budget; alerts on spikes.

## 9. Model security

- Models promoted only through the eval gate ([07 §10](07-ai-and-agent-engineering.md)).
- Training data provenance kept per pair (who, when, consent).
- Tuned model weights stored in a private bucket; served only inside the project.

## 10. Known security gaps (design stage)

| ID | Gap | Recommended remediation |
|---|---|---|
| SEC-1 | No threat-model review by anyone but the author | External review before any pilot |
| SEC-2 | PII detector not chosen; quality unknown | Evaluate Cloud DLP vs. an open library on a labelled sample |
| SEC-3 | Hosted LLM data residency unresolved | Confirm provider region options and terms; Vertex-hosted models are one path |
| SEC-4 | Leak detector can be beaten across many turns | Track cumulative disclosure per problem, not only per reply |
| SEC-5 | Scheduler running inside the web service shares its identity | Separate job identity, or Cloud Scheduler with a dedicated service account |
| SEC-6 | No penetration or load testing planned yet | Add before pilot |
