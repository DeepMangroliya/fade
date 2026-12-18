# Changelog

Newest first. Project events and documentation changes.

## 2026-12-18
- Built the system end to end on a local stack (ADR-0014): shared and data-access layers,
  slide ingestion with hybrid retrieval (ADR-0015), the Socratic tutor turn, AG-UI streaming
  with server-built A2UI views (ADR-0013), the instructor studio, the advisor, and the web app.
- Ingested MIT OCW 6.0001 lectures 1–6 (CC BY-NC-SA 4.0): 197 pages, 181 chunks.
- Added the retrieval evaluation, the tutor benchmark (`docs/benchmarks/`) and 12 live
  end-to-end scenarios in the web app; all 12 pass.
- Gates run in parallel (`scripts/gates.sh`), with unit tests spread across cores.
- Journal entries J-009 to J-015; implementation record in 05 §1.

## 2026-12-17
- Created the documentation set (`docs/`): index, docs 01–14, ADR-0001…0012,
  research evidence, diagram and runbook indexes. All capabilities marked 📐 Designed.
- Renamed project *Socratic Copilot* → *Scaffold*; folder renamed; `DESIGN.md` updated.
- Wrote the original design (`DESIGN.md`).
- Chose tutor + advisor on one backend from five candidate ideas.
- Researched Ontario college pressures and AI-in-education literature.
- Fixed the technology stack to the author's professional stack, public packages only.
