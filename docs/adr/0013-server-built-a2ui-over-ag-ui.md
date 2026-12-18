# ADR-0013 — Server-built A2UI views carried in AG-UI CUSTOM events

- **Date:** 2026-12-18 · **Status:** Accepted
- **Context:** The tutor must show structured views (hint level, citations, practice cards, grading) next to streamed text. A common alternative lets the model call a UI tool whose output is validated against a catalog.
- **Problem:** A small local model is unreliable at tool calls and JSON. Model-written UI would also let a prompt injection change what a student sees.
- **Options:** (1) Model writes A2UI through a validated tool. (2) Server code builds A2UI views from facts (decisions, citations, grades) and sends them as AG-UI `CUSTOM` events named `a2ui.operations`. (3) Ad-hoc JSON events with a custom renderer.
- **Decision:** Option 2, keeping the A2UI 1.0 message shapes (`createSurface`, `updateComponents`) and a JSON catalog (`presentation/a2ui/scaffold-catalog.json`).
- **Rationale:** The views show code decisions, so code should build them. Every view is validated on the server before sending, and the browser drops unknown components, wrong versions and broken references. That is tested live in the "Malformed A2UI is contained" scenario.
- **Negative:** The model cannot invent new layouts; each new view needs code.
- **Revisit when:** A larger model is the default and model-composed views are wanted. Then add option 1 behind the same validator.
