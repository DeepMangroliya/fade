# 01 — Project overview

**Status of this document:** reflects the design stage (2026-12-17).

## 1. What Scaffold is

Scaffold is an AI learning-support platform for a college, with three
assistants on one backend:

| Assistant | User | Purpose | Status |
|---|---|---|---|
| **Tutor** | Student | Helps with a course's material by guiding, not answering; remembers what each student has mastered | 📐 Designed |
| **Studio** | Instructor | Uploads course material and solution keys; approves explanations the system proposes; ranks tutor replies | 📐 Designed |
| **Advisor** | Academic advisor | Finds students who are starting to struggle; answers plain-English questions about learning activity; drafts outreach for approval | 📐 Designed |

The name comes from *instructional scaffolding*: support that is removed as the
learner gains mastery. That is what the tutor's hint ladder and fading mastery
model do ([08](08-memory-and-knowledge-systems.md)).

## 2. Original problem statement

The project began with a personal brief, not a client request:

> Build a personal project: an AI tutor for an Ontario college. It must be enterprise-grade — memory, a knowledge loop,
> RLHF-style feedback — and use the same infrastructure components and tech
> stack as the author's professional project, while being
> a completely new project. Base it on research into what educational
> institutions actually struggle with.

Two constraints came with that brief and shaped everything after:

1. **Same stack, new code.** The technology choices were fixed in advance
   (Python, Pydantic AI, FastAPI, Firestore, BigQuery, Valkey, GCS, Phoenix).
   This is why [04](04-technology-stack.md) documents *fit and trade-offs* for each
   technology rather than a from-scratch selection. See [ADR-0001](adr/0001-separate-codebase-public-packages.md).
2. **Research first.** The product had to follow from evidence about the
   sector, not from the technology.

## 3. How the idea was chosen

Chronology is in the [journal](11-engineering-challenges.md); summary here.

1. **Stack inventory.** The professional project's dependency manifest was read
   to fix the technology list. Its private platform packages come from an
   employer and were excluded from Scaffold.
2. **Sector research** (sources in [research/evidence.md](research/evidence.md)):
   - Ontario colleges lost large international-student revenue after the
     federal cap, and several suspended programs. Staff capacity is shrinking.
   - Roughly 30% of first-year students (US data) do not return; alerts based on
     midterm grades arrive too late, and risk factors change during the term.
   - EDUCAUSE's 2027 list puts "where AI adds real value" at No. 1, with data
     governance also listed.
   - A chatbot with staff hand-off (Georgia State's Pounce) cut summer melt
     from 15.4% to 12.1% in a randomized trial.
3. **AI-in-education research:**
   - A purpose-built AI tutor produced more than twice the learning gains of an
     active-learning class (Kestin et al., 2025).
   - Unrestricted GPT-4 access lowered later exam performance by 17%; a
     tutor with guardrails largely removed that harm (Bastani et al., PNAS 2025).
   - Recent work models student mastery with forgetting (TASA, MERIT) and
     trains tutors on preferences (LearnLM, Dinucu-Jianu 2025, DPO studies).
4. **Five candidate products** were compared: Socratic course tutor,
   advisor early alert, international-student navigator, rubric feedback
   assistant, and program-health analytics.
5. **Decision:** the course tutor as the main product, with the advisor early
   alert as a second assistant on the same backend. Reasons: it is the only
   option that naturally exercises all three required loops (memory,
   knowledge, feedback), and it addresses two documented problems at once —
   retention and doing more with fewer staff.
6. **Design** written the same day ([`../DESIGN.md`](../DESIGN.md)), then the
   project renamed from the working title *Socratic Copilot* to *Scaffold*.

## 4. How problems map to capabilities

| Documented problem | Capability | Where |
|---|---|---|
| Fewer staff for the same students | 24/7 tutor; advisor assistant that drafts outreach | [05 §1](05-engineering-implementation.md), [05 §8](05-engineering-implementation.md) |
| Unrestricted AI harms learning | Deterministic hint ladder + answer-leak check | [ADR-0008](adr/0008-deterministic-pedagogy-policy.md), [07 §6](07-ai-and-agent-engineering.md) |
| Tutors forget students | Per-concept mastery with forgetting curve | [08 §2](08-memory-and-knowledge-systems.md) |
| Late, static risk alerts | Weekly re-scored risk from learning activity | [05 §8](05-engineering-implementation.md) |
| Generic models teach poorly | Instructor preferences → reward model → DPO | [07 §9](07-ai-and-agent-engineering.md), [ADR-0010](adr/0010-preference-learning-not-full-rlhf.md) |
| Institutions want governed AI | Human approval, audit log, privacy controls | [09](09-security-and-privacy.md) |

## 5. Differentiators

- **Pedagogy enforced by code, not prompt wording.** Hint level is decided by a
  deterministic policy before the model runs, and an output check blocks
  answer leaks ([ADR-0008](adr/0008-deterministic-pedagogy-policy.md)).
- **Three closed loops.** Memory (per student), knowledge (per course,
  instructor-approved), feedback (per model, gated by evaluation).
- **Course packs.** A new course is data — concept map, objectives, solution
  keys, eval cases — not code ([ADR-0003](adr/0003-course-packs-as-data.md)).
- **Honest ML scope.** Preference learning with a reward model and DPO, named
  as such, not presented as full RLHF ([ADR-0010](adr/0010-preference-learning-not-full-rlhf.md)).

## 6. How the vision has evolved so far

| Date | Change | Why |
|---|---|---|
| 2026-12-17 | Five ideas narrowed to tutor + advisor on one backend | Only combination covering all three loops |
| 2026-12-17 | Renamed *Socratic Copilot* → *Scaffold* | Author asked for a stronger name; *scaffolding* describes the product's core behaviour |

Further evolution will be recorded here and in the [changelog](changelog.md).
