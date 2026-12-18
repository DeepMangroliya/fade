# Scaffold — engineering documentation

The engineering record of Scaffold: what it is meant to do, why each decision
was made, what has actually been built, and what is still open.

**Snapshot date:** 2026-12-18 · **Project stage:** working local build; all three products run end to end

> **Read this first.** Scaffold now runs end to end on a laptop: real MIT
> OpenCourseWare slides, a local open model (Ollama `qwen2.5:3b`), and local
> emulators for Firestore, BigQuery and Cloud Storage. Every number in these docs
> was measured on that stack and links to its record in [10](10-testing-and-evaluation.md)
> or [benchmarks/](benchmarks/). Nothing has run in a cloud deployment or with
> real students; the student-activity data is synthetic. Section 1 of
> [05](05-engineering-implementation.md) is the source of truth for what exists.

## Status labels (used everywhere)

| Label | Meaning |
|---|---|
| ✅ **Verified** | Implemented and checked by a test or a measurement recorded in [10](10-testing-and-evaluation.md) |
| 🟡 **Implemented** | Code exists but is not yet validated |
| 📐 **Designed** | Specified in these docs; no code yet |
| 🗓️ **Planned** | On the roadmap; design not detailed yet |
| 💡 **Proposed** | An idea under consideration; not committed to |

## Index

| # | Document | Answers |
|---|---|---|
| 01 | [Project overview](01-project-overview.md) | What is Scaffold, where did it come from, how has it evolved? |
| 02 | [Requirements and product vision](02-requirements-and-product-vision.md) | Who is it for, what must it do, what is out of scope? |
| 03 | [System architecture](03-system-architecture.md) | How is it structured, how does a request flow? |
| 04 | [Technology stack](04-technology-stack.md) | Why each technology, and what it owns |
| 05 | [Engineering implementation](05-engineering-implementation.md) | Each subsystem: problem, design, interfaces, tests, risks |
| 06 | [Data architecture](06-data-architecture.md) | Collections, tables, cache keys, retention |
| 07 | [AI and agent engineering](07-ai-and-agent-engineering.md) | Prompts, retrieval, guardrails, preference learning, evaluation |
| 08 | [Memory and knowledge systems](08-memory-and-knowledge-systems.md) | Student model, forgetting, knowledge-card loop |
| 09 | [Security and privacy](09-security-and-privacy.md) | Threats, controls, Ontario privacy context, gaps |
| 10 | [Testing and evaluation](10-testing-and-evaluation.md) | Test suites, eval sets, the results record |
| 11 | [Engineering journal](11-engineering-challenges.md) | What actually happened, in order |
| 12 | [Performance and scalability](12-performance-and-scalability.md) | Workload model, targets, how they'll be measured |
| 13 | [Deployment and operations](13-deployment-and-operations.md) | Environments, CI/CD, monitoring, runbooks |
| 14 | [Current state and roadmap](14-current-state-and-roadmap.md) | What's done, debt and limits registers, open questions |
| — | [ADRs](adr/README.md) | One record per significant decision |
| — | [Research evidence](research/evidence.md) | Sources, what each one supports, what was not verified |
| — | [Diagrams](diagrams/README.md) · [Runbooks](runbooks/README.md) | |
| — | [Changelog](changelog.md) | Dated history of the project and these docs |

The original design snapshot is [`../DESIGN.md`](../DESIGN.md). It is kept
unchanged as a historical record; these docs supersede it where they differ.

## Reading paths

- **New engineer:** 01 → 03 → 05 → 06 → 13.
- **Senior reviewer:** 01 → 03 → [ADRs](adr/README.md) → 07 → 08 → 11 → 14.
- **ML engineer:** 07 → 08 → 10.
- **Security / privacy reviewer:** 09 → 06 → 14 (security gaps).

## How these docs are maintained

These are living documents. The rules:

1. **Change code, change docs, same commit.** A pull request that changes
   behaviour updates the matching section and status label.
2. **A new significant decision gets an ADR** before or with the code. A
   reversed decision gets a new ADR that supersedes the old one; old ADRs are
   never edited except to set their status.
3. **Status labels move only on evidence.** 📐 → 🟡 needs merged code;
   🟡 → ✅ needs a test or a measurement recorded in doc 10 with its date and commit.
4. **Every challenge goes in the journal** (doc 11) when it happens, not
   afterwards from memory.
5. **Registers are updated, not rewritten:** technical debt, limitations and
   open questions live in doc 14; close entries with a date instead of deleting them.
6. **Numbers carry provenance:** any metric states what produced it (test name,
   script, commit, date). A number without provenance is removed.

## Documentation review (2026-12-17)

| Question | Answer today |
|---|---|
| Can a new engineer understand the system? | The *design*, yes. There is no system yet |
| Can someone reproduce the environment? | **No.** No repo, config or infrastructure exists; [13](13-deployment-and-operations.md) gives the planned steps |
| Can someone trace a request end to end? | On paper: [03 §5–6](03-system-architecture.md). Not against code |
| Is every technology choice explained? | Yes, with the stack constraint stated honestly ([04](04-technology-stack.md), [ADR-0001](adr/0001-separate-codebase-public-packages.md)) |
| Are decisions backed by evidence? | Research-backed where cited; LangGraph and other alternatives were compared on paper, not prototyped |
| Does the documentation match the code? | Nothing to compare yet. First check at M1 |
| Are failures and challenges recorded? | Design-stage ones only ([11](11-engineering-challenges.md)); none from building yet |
| Are risks explicit? | Yes: SEC-1…6, LIM-1…5, Q-01…09 ([09](09-security-and-privacy.md), [14](14-current-state-and-roadmap.md)) |
| Are results separated from targets? | Yes; the results record is empty ([10 §4](10-testing-and-evaluation.md)) |
| Can the author explain and defend every design choice? | Yes for the design and its reasons. Implementation depth arrives with the milestones |

**Biggest gap:** everything after design. The docs become an implementation
record only as M1–M9 land and update them.

## Ownership

Single maintainer project. Every doc is owned by the project author; when a
team exists, assign one owner per doc in this table.
