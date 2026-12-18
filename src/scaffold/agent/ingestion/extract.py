"""Turn an uploaded file into pages of text: PDF slides, PowerPoint, Word or Markdown."""

from __future__ import annotations

import io
from dataclasses import dataclass

import defusedxml
from docx import Document
from pptx import Presentation
from pypdf import PdfReader

from scaffold.shared.exceptions import IngestionError

# Office files are zip archives of XML; this blocks entity-expansion attacks in the parsers below.
defusedxml.defuse_stdlib()

MAX_BYTES = 25 * 1024 * 1024


@dataclass(frozen=True)
class Page:
    number: int
    text: str


def extract_pages(data: bytes, filename: str) -> list[Page]:
    """Return the file's pages in order; Word and Markdown files count as one page per heading block."""
    if len(data) > MAX_BYTES:
        raise IngestionError(f"{filename} is over the {MAX_BYTES // (1024 * 1024)} MB limit")
    kind = filename.rsplit(".", 1)[-1].lower()
    readers = {"pdf": _pdf, "pptx": _pptx, "docx": _docx, "md": _markdown, "txt": _markdown}
    if kind not in readers:
        raise IngestionError(f"{filename}: unsupported file type .{kind}")
    try:
        pages = readers[kind](data)
    except IngestionError:
        raise
    except Exception as exc:
        raise IngestionError(f"{filename} could not be read: {exc}") from exc
    if not any(p.text.strip() for p in pages):
        raise IngestionError(f"{filename} has no extractable text (scanned images are not supported)")
    return pages


def _pdf(data: bytes) -> list[Page]:
    reader = PdfReader(io.BytesIO(data))
    return [Page(i, page.extract_text() or "") for i, page in enumerate(reader.pages, start=1)]


def _pptx(data: bytes) -> list[Page]:
    deck = Presentation(io.BytesIO(data))
    pages = []
    for i, slide in enumerate(deck.slides, start=1):
        lines = [shape.text_frame.text for shape in slide.shapes if shape.has_text_frame]
        pages.append(Page(i, "\n".join(lines)))
    return pages


def _docx(data: bytes) -> list[Page]:
    doc = Document(io.BytesIO(data))
    return _split_on_headings(
        [(p.style.name.startswith("Heading") if p.style else False, p.text) for p in doc.paragraphs]
    )


def _markdown(data: bytes) -> list[Page]:
    lines = data.decode("utf-8", errors="replace").splitlines()
    return _split_on_headings([(line.startswith("#"), line.lstrip("# ")) for line in lines])


def _split_on_headings(lines: list[tuple[bool, str]]) -> list[Page]:
    pages: list[Page] = []
    current: list[str] = []
    for is_heading, text in lines:
        if is_heading and current:
            pages.append(Page(len(pages) + 1, "\n".join(current)))
            current = []
        current.append(text)
    if current:
        pages.append(Page(len(pages) + 1, "\n".join(current)))
    return pages
