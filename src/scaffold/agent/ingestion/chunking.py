"""Split slide pages into retrievable chunks that keep their page number and slide title."""

from __future__ import annotations

import re
from dataclasses import dataclass

from scaffold.agent.ingestion.extract import Page

# Slides are short; one slide is a natural chunk. Long pages are split near this many words.
MAX_WORDS = 220
# Slides with fewer words are merged into the next slide that has the same title.
MIN_WORDS = 25
# Footer lines repeated on every slide, e.g. "6.0001 LECTURE 6 20".
_FOOTER = re.compile(r"^\s*\d+\.\d+\s+LECTURE\s+\d+\s+\d+\s*$", re.IGNORECASE | re.MULTILINE)
_LICENCE_PAGE = "MIT OpenCourseWare"


@dataclass(frozen=True)
class Chunk:
    page: int
    section: str
    text: str


def chunk_pages(pages: list[Page]) -> list[Chunk]:
    """One chunk per slide, continuation slides merged, licence pages dropped, long slides split."""
    slides = [_clean(p) for p in pages if not p.text.strip().startswith(_LICENCE_PAGE)]
    merged = _merge_short(slides)
    return [piece for chunk in merged for piece in _split_long(chunk)]


def _clean(page: Page) -> Chunk:
    text = _FOOTER.sub("", page.text).strip()
    lines = [line for line in text.splitlines() if line.strip()]
    title = lines[0].strip() if lines else f"Page {page.number}"
    return Chunk(page.number, title[:80], "\n".join(lines))


def _merge_short(slides: list[Chunk]) -> list[Chunk]:
    merged: list[Chunk] = []
    for slide in slides:
        if merged and _words(merged[-1].text) < MIN_WORDS and merged[-1].section == slide.section:
            last = merged.pop()
            slide = Chunk(last.page, last.section, f"{last.text}\n{slide.text}")
        merged.append(slide)
    return [c for c in merged if _words(c.text) >= 4]


def _split_long(chunk: Chunk) -> list[Chunk]:
    lines = chunk.text.splitlines()
    pieces: list[Chunk] = []
    current: list[str] = []
    for line in lines:
        if current and _words("\n".join([*current, line])) > MAX_WORDS:
            pieces.append(Chunk(chunk.page, chunk.section, "\n".join(current)))
            current = [chunk.section]
        current.append(line)
    pieces.append(Chunk(chunk.page, chunk.section, "\n".join(current)))
    return pieces


def _words(text: str) -> int:
    return len(text.split())
