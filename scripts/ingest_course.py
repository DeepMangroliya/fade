"""Ingest the course pack's downloaded slides into Cloud Storage and the vector index."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

from scaffold.agent.ingestion.pipeline import IngestionPipeline
from scaffold.courses import PACKS
from scaffold.data_access.registration import build_data_access
from scaffold.shared.settings import ScaffoldSettings

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"


async def main(pack_id: str) -> None:
    settings = ScaffoldSettings()
    data = build_data_access(settings)
    await data.prepare()
    pack = PACKS[pack_id]
    pipeline = IngestionPipeline(data.materials, data.index, data.embedder)
    for document in pack.documents:
        path = RAW / f"6.0001-Lec{document.id.removeprefix('lec')}.pdf"
        report = await pipeline.ingest(pack, document, path.read_bytes(), path.name)
        print(
            f"{report.document_id}: {report.pages} pages -> {report.chunks} chunks"
            f"{' (ligatures repaired)' if report.ligatures_repaired else ''}"
        )
    print("indexed chunks:", await data.index.count(pack.id))
    await data.close()


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "intro_python"))
