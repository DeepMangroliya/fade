"""Clean text extracted from slides so keyword search and embeddings see real words."""

from __future__ import annotations

import re

# Private-use glyphs some slide decks use for bullets and arrows.
_GLYPHS = {"": "•", "": "→", "": "•", "": "•", "◦": "-", "§": "•"}
# A capital S inside a lowercase word, e.g. "dicSonaries": one deck's font maps the "ti" ligature to S.
_LIGATURE_S = re.compile(r"(?<=[a-z])S(?=[a-z])")
# Decks with this many broken-ligature words get the repair; a few real camelCase names stay untouched.
_LIGATURE_THRESHOLD = 20


def needs_ligature_repair(full_text: str) -> bool:
    return len(_LIGATURE_S.findall(full_text)) >= _LIGATURE_THRESHOLD


def normalize(text: str, *, repair_ligatures: bool = False) -> str:
    for glyph, replacement in _GLYPHS.items():
        text = text.replace(glyph, replacement)
    if repair_ligatures:
        text = _LIGATURE_S.sub("ti", text)
    text = text.replace("\r", "\n").replace("\t", " ")
    text = re.sub(r"[  ]{2,}", " ", text)
    text = re.sub(r"\n\s*\n+", "\n", text)
    return text.strip()
