"""Tie a reply's [S#] markers to the passages actually retrieved, and check each cited sentence against them."""

from __future__ import annotations

import re
from dataclasses import dataclass

from scaffold.shared.evidence import Citation, Passage

_MARKER = re.compile(r"\[S(\d+)\]")
_SENTENCE = re.compile(r"(?<=[.!?])\s+|\n+")
_WORD = re.compile(r"[a-z0-9_]+")
_STOPWORDS = frozenset(
    [
        "a",
        "an",
        "the",
        "and",
        "or",
        "but",
        "if",
        "then",
        "else",
        "of",
        "to",
        "in",
        "on",
        "for",
        "with",
        "by",
        "is",
        "are",
        "was",
        "were",
        "be",
        "been",
        "it",
        "its",
        "this",
        "that",
        "these",
        "those",
        "as",
        "at",
        "from",
        "you",
        "your",
        "we",
        "our",
        "can",
        "will",
        "would",
        "should",
        "could",
        "do",
        "does",
        "did",
        "not",
        "no",
        "so",
        "than",
        "too",
        "very",
        "just",
        "there",
        "here",
        "what",
        "which",
        "who",
        "how",
        "why",
        "when",
        "where",
        "also",
        "into",
        "out",
        "up",
        "about",
        "over",
    ]
)
SNIPPET_CHARS = 220


@dataclass(frozen=True)
class GroundingReport:
    """What a reply cites and how well its citations hold up, all computed without a model."""

    text: str
    citations: list[Citation]
    fabricated_markers: int  # markers naming a source that was not retrieved; removed from ``text``
    cited_sentences: int
    unsupported_sentences: int
    uncited_claims: int  # declarative sentences with no marker while evidence existed

    @property
    def unsupported_rate(self) -> float:
        return self.unsupported_sentences / self.cited_sentences if self.cited_sentences else 0.0


def source_block(passages: list[Passage]) -> str:
    """Render passages for the prompt, each labelled with the marker the model must cite it by."""
    return "\n\n".join(
        f"[S{i}] {p.document_title}, slide {p.page} ({p.section})\n{p.text}"
        for i, p in enumerate(passages, 1)
    )


def ground(reply: str, passages: list[Passage], min_support: float) -> GroundingReport:
    fabricated = sum(1 for m in _MARKER.findall(reply) if not 1 <= int(m) <= len(passages))
    text = _MARKER.sub(lambda m: m.group(0) if 1 <= int(m.group(1)) <= len(passages) else "", reply)
    used: dict[int, bool] = {}
    cited = unsupported = uncited = 0
    for sentence in (s.strip() for s in _SENTENCE.split(text) if s.strip()):
        markers = {int(m) for m in _MARKER.findall(sentence)}
        if not markers:
            uncited += _is_claim(sentence) and bool(passages)
            continue
        cited += 1
        supported = any(support(sentence, passages[m - 1].text) >= min_support for m in markers)
        unsupported += not supported
        for m in markers:
            used[m] = used.get(m, False) or supported
    citations = [_citation(m, passages[m - 1], ok) for m, ok in sorted(used.items())]
    return GroundingReport(text.strip(), citations, fabricated, cited, unsupported, uncited)


def support(sentence: str, passage: str) -> float:
    """Share of the sentence's content words that also appear in the passage."""
    words = _content_words(_MARKER.sub("", sentence))
    if not words:
        return 1.0
    return len(words & _content_words(passage)) / len(words)


def _content_words(text: str) -> set[str]:
    return {w for w in _WORD.findall(text.lower()) if w not in _STOPWORDS and len(w) > 1}


def _is_claim(sentence: str) -> bool:
    return not sentence.endswith("?") and len(_content_words(sentence)) >= 4


def _citation(marker: int, passage: Passage, supported: bool) -> Citation:
    snippet = " ".join(passage.text.split())[:SNIPPET_CHARS]
    return Citation(
        marker=marker,
        chunk_id=passage.chunk_id,
        document_title=passage.document_title,
        page=passage.page,
        section=passage.section,
        snippet=snippet,
        source_url=passage.source_url,
        supported=supported,
    )
