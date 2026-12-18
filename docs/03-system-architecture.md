# 03 — System architecture

**Status:** 📐 Designed. Every diagram here shows the *intended* architecture;
none of it is built. When code lands, diagrams are updated to match the code,
not the other way round.

## 1. Principles

| Principle | What it means here | Why |
|---|---|---|
| Dependencies point down only | `presentation → agent → data_access → shared` | Business logic stays testable without HTTP or cloud clients; enforced by `import-linter` ([ADR-0002](adr/0002-four-layer-architecture.md)) |
| All external I/O in `data_access` | No Firestore/BigQuery/Redis client outside that layer | One place to mock, secure and observe I/O |
| Wire once, inject everywhere | Long-lived clients built in `registration.py` modules | No hidden construction in request paths |
| Course knowledge is data | Course packs outside the layers, importing only `shared` | New course = no code change ([ADR-0003](adr/0003-course-packs-as-data.md)) |
| Policy in code, language in the model | Hint level, permissions, SQL safety decided deterministically | Model output can't bypass a rule ([ADR-0008](adr/0008-deterministic-pedagogy-policy.md)) |
| Humans approve anything that changes what others see | Knowledge cards, outreach messages, model promotion | Accountability in an education setting ([ADR-0009](adr/0009-human-approval-gates.md)) |

## 2. System context

```mermaid
flowchart TB
  student([Student]) --> web[Scaffold web client]
  instructor([Instructor]) --> web
  advisor([Advisor]) --> web
  web -- HTTPS, AG-UI over SSE --> api[Scaffold backend]
  api --> llm[(Hosted LLM API<br/>Anthropic / Google)]
  api --> gcp[(GCP: Firestore, BigQuery,<br/>Cloud Storage, Vertex embeddings)]
  api --> cache[(Valkey / Memorystore)]
  api -. traces .-> phoenix[(Phoenix)]
  train[Offline training job<br/>TRL on GPU] --> gcp
  train -. reward model / tuned model .-> api
```

External systems deliberately *not* in context for the first version: the
college LMS, the student information system, email delivery (outreach is
recorded, not sent — see [05 §8](05-engineering-implementation.md)).

## 3. Layers and their responsibilities

| Layer | Owns | Must not |
|---|---|---|
| `presentation/` | FastAPI routes, request schemas, JWT auth, AG-UI SSE streaming, app bootstrap | Run multi-step business flows; touch storage clients |
| `agent/` | The three surfaces, turn lifecycle, pedagogy policy, guardrails, memory logic, knowledge loop, feedback signals, prompts, LLM-callable tools | Import cloud SDKs; know which database is underneath |
| `data_access/` | Firestore repositories, BigQuery client, Valkey / redisvl, GCS, embeddings, schema graph for text-to-SQL | Import `pydantic_ai`; import `agent` |
| `shared/` | `Scope` (who is asking, for which course), settings, exceptions, tracing helpers, course-pack contract types | Do I/O; hold business rules |
| `courses/<pack>/` | Concept map, objectives, solution keys, assessment calendar, prompt notes, golden evals | Import anything but `shared` |
| `training/` (offline) | Dataset builder, reward model, DPO, evaluation harness, simulated students | Be imported by the online service |

Contracts planned in `pyproject.toml` (`[tool.importlinter]`): the layer
contract; `data_access` never imports `pydantic_ai`; `courses` imports only
`shared`; nothing under `src/` imports `training`.

## 4. Components

```mermaid
flowchart LR
  subgraph presentation
    R1[api/tutor_chat]
    R2[api/studio]
    R3[api/advisor_chat]
    R4[api/feedback]
    SSE[streaming]
    AUTH[auth]
  end
  subgraph agent
    TS[turn/lifecycle]
    TUT[surfaces/tutor]
    STU[surfaces/studio]
    ADV[surfaces/advisor]
    PED[pedagogy: hint_policy, leak_detector]
    GR[guardrails]
    MEM[memory: summarizer, mastery]
    KN[knowledge: stuck_detector, cards, effectiveness]
    FB[feedback: signals]
    TOOLS[tools: search_course, get_mastery, query_bigquery]
  end
  subgraph data_access
    FS[firestore repos]
    BQ[bigquery client]
    VK[valkey + redisvl]
    GCS[gcs store]
    EMB[embedder]
    SG[schema graph]
  end
  R1 --> TS --> TUT
  R3 --> TS --> ADV
  R2 --> STU
  TUT --> PED & GR & MEM & TOOLS
  ADV --> TOOLS
  STU --> KN & FB
  TOOLS --> VK & BQ & FS
  MEM --> FS
  KN --> FS & BQ
  FB --> FS
```

## 5. Request lifecycle — tutor turn

```mermaid
sequenceDiagram
  participant C as Web client
  participant API as presentation/api/tutor_chat
  participant TS as agent/turn TurnService
  participant G as guardrails
  participant P as pedagogy/hint_policy
  participant A as surfaces/tutor (Pydantic AI)
  participant L as pedagogy/leak_detector
  participant D as data_access
  C->>API: POST /api/v1/tutor/{course_id} (AG-UI RunAgentInput, JWT)
  API->>API: verify JWT, build Scope(student, course)
  API->>TS: run_turn(scope, message)
  TS->>G: screen input (injection, PII, integrity)
  G-->>TS: ok / concept-only mode / refuse
  TS->>D: load mastery, last summary, approved cards
  TS->>P: choose hint level(attempts, mastery, mode)
  TS->>A: run(level, context)
  A->>D: tool: search_course(query) via redisvl
  A-->>TS: draft reply (streamed)
  TS->>L: check draft vs solution key at level
  alt too close to the answer
    TS->>A: regenerate with stricter instruction
  end
  TS-->>API: stream events
  API-->>C: SSE: TEXT_MESSAGE_* events
  TS->>D: persist message, event row, mastery update (after stream)
```

**Streaming and the leak check.** A check on the *whole* reply conflicts with
token streaming. Designed resolution: the tutor streams normally at levels 0–2,
where the risk is low and a rolling check runs on buffered sentences; at levels
3–4 and in assessment mode it buffers the full reply, checks it, then emits.
This trade-off (latency vs. safety) is open question Q-04 in [14](14-current-state-and-roadmap.md).

## 6. Request lifecycle — advisor question

```mermaid
sequenceDiagram
  participant C as Advisor client
  participant API as presentation/api/advisor_chat
  participant A as surfaces/advisor
  participant SG as data_access/schema graph
  participant V as SQL validator (sqlglot)
  participant BQ as BigQuery
  C->>API: "Which first-years in Business slipped this month?"
  API->>A: run(scope: advisor, programs=[BUS])
  A->>SG: get relevant tables (slice)
  A->>A: write SQL
  A->>V: validate(sql, scope)
  V-->>A: parsed; tables allow-listed; row filter injected; or ModelRetry
  A->>BQ: run with byte cap + dry run first
  BQ-->>A: rows
  A-->>C: answer + table view (A2UI)
```

## 7. State management

| State | Where | Lifetime |
|---|---|---|
| Per-request identity | `Scope` object, built once at the route | One request |
| Conversation window | Loaded from Firestore at turn start | Session |
| Session summary, mastery | Firestore | Course length + retention window |
| Course chunks (vectors) | Valkey via redisvl | Until course material changes |
| Analytics, risk, feedback | BigQuery | Retention policy per table |
| Uploaded files | GCS | Course length |

The backend is stateless between requests, so instances can be added or removed
freely ([12](12-performance-and-scalability.md)).

## 8. Background work

A single in-process scheduler (`croniter`) runs the designed jobs: nightly
feedback export to BigQuery, nightly mastery snapshot, weekly stuck detection,
weekly risk scoring, weekly card effectiveness review. On Cloud Run this needs
care — instances scale to zero and can run several copies — so jobs must be
idempotent and use a Firestore lease to run once. Alternative: Cloud Scheduler
calling an authenticated endpoint. Choice open (Q-05).

## 9. Failure handling

| Failure | Designed behaviour |
|---|---|
| LLM API error / timeout | Retry once with backoff; then a friendly error event; trace marked failed |
| Retrieval (Valkey) down | Tutor answers without course grounding, says so, and lowers max hint level |
| Firestore read fails | Turn proceeds without memory; mastery update queued for retry |
| BigQuery error in advisor | Recoverable SQL errors → `ModelRetry` to the model; backend faults → `ToolBackendError` shown as "data unavailable" |
| Leak detector unsure | Fail closed: treat as a leak and regenerate at a lower level |
| Scheduler job crash | Lease expires; next run retries; job is idempotent |

## 10. Extensibility

- **New course:** add a pack under `courses/`.
- **New assistant:** new module in `agent/surfaces/`, its prompt in `agent/prompts/`, a route, and a name mapping.
- **New tool:** executor in `agent/tools/` plus a registry entry.
- **New model:** config switch; promotion only through the evaluation gate ([07 §10](07-ai-and-agent-engineering.md)).
