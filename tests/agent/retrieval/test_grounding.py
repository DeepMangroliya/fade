from scaffold.agent.retrieval.grounding import ground, source_block
from scaffold.shared.evidence import Passage


def _p(page: int, text: str) -> Passage:
    return Passage(
        chunk_id=f"c{page}",
        course_id="c",
        document_id="lec5",
        document_title="Lecture 5",
        document_version="f16",
        source_url="https://x",
        page=page,
        section="LISTS",
        text=text,
    )


PASSAGES = [
    _p(19, "an alias is another name for the same list object; changing one changes the other"),
    _p(20, "clone a list with chunk = list[:] to make a new copy"),
]


def test_markers_map_to_retrieved_passages_with_page_and_snippet() -> None:
    report = ground("An alias is another name for the same list object [S1].", PASSAGES, 0.18)
    assert [(c.marker, c.page, c.supported) for c in report.citations] == [(1, 19, True)]


def test_markers_for_sources_never_retrieved_are_removed_and_counted() -> None:
    report = ground("Lists are fast [S7].", PASSAGES, 0.18)
    assert report.fabricated_markers == 1 and "[S7]" not in report.text and not report.citations


def test_citation_that_does_not_match_its_passage_is_marked_unsupported() -> None:
    report = ground("Dictionaries map keys to values using hashing tables [S2].", PASSAGES, 0.18)
    assert report.unsupported_sentences == 1 and report.citations[0].supported is False


def test_questions_are_not_counted_as_uncited_claims() -> None:
    report = ground("What happens to a when you change b?", PASSAGES, 0.18)
    assert report.uncited_claims == 0


def test_source_block_labels_each_passage() -> None:
    assert source_block(PASSAGES).startswith("[S1] Lecture 5, slide 19 (LISTS)")
