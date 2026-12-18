"""Tag chunks with the course concepts they teach, from the pack's keywords."""

from __future__ import annotations

from scaffold.shared.packs import CoursePack

# A concept needs this many keyword hits in a chunk before the chunk counts as teaching it.
MIN_HITS = 2


def tag_concepts(text: str, pack: CoursePack) -> list[str]:
    lowered = text.lower()
    tags = []
    for concept in pack.concepts:
        hits = sum(lowered.count(k.lower()) for k in concept.keywords)
        if hits >= MIN_HITS:
            tags.append(concept.id)
    return tags
