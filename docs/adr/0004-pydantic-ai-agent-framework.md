# ADR-0004 — Pydantic AI as the agent framework

- **Date:** 2026-12-17 · **Status:** Accepted (design)
- **Context:** Each turn is deterministic code around one main model run, with typed tools and typed helper outputs.
- **Options:** (1) Pydantic AI. (2) LangGraph. (3) LlamaIndex. (4) Raw provider SDKs.
- **Decision:** Pydantic AI.
- **Rationale:** Part of the fixed stack (ADR-0001); typed tools and outputs; `ModelRetry` for self-correcting tool errors; several providers behind one interface; AG-UI adapter; OpenInference instrumentation. Scaffold's orchestration is plain Python, so LangGraph's state-graph model adds little.
- **Honest note:** LangGraph was not prototyped; the comparison is from documentation and the stack constraint.
- **Negative:** Smaller ecosystem than LangChain/LangGraph; API still evolving.
- **Risks:** Breaking changes — pin a major version.
- **Revisit when:** Orchestration needs durable multi-step workflows with checkpoints and human pauses spanning days.
