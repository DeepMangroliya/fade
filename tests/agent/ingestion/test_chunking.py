from scaffold.agent.ingestion.chunking import MAX_WORDS, chunk_pages
from scaffold.agent.ingestion.extract import Page


def test_one_chunk_per_slide_keeps_page_and_title() -> None:
    pages = [Page(1, "STRINGS\n" + "word " * 40), Page(2, "LISTS\n" + "item " * 40)]
    chunks = chunk_pages(pages)
    assert [(c.page, c.section) for c in chunks] == [(1, "STRINGS"), (2, "LISTS")]


def test_short_continuation_slide_merges_into_next_with_same_title() -> None:
    pages = [Page(4, "SCOPE DETAILS\nshort"), Page(5, "SCOPE DETAILS\n" + "frame " * 40)]
    chunks = chunk_pages(pages)
    assert len(chunks) == 1 and chunks[0].page == 4


def test_licence_pages_and_footers_are_dropped() -> None:
    pages = [
        Page(1, "TOPIC\n" + "a b " * 30 + "\n6.0001 LECTURE 6 20"),
        Page(2, "MIT OpenCourseWare\nlicence text"),
    ]
    chunks = chunk_pages(pages)
    assert len(chunks) == 1 and "LECTURE 6" not in chunks[0].text


def test_long_slide_is_split_under_the_word_limit() -> None:
    pages = [Page(1, "BIG\n" + "\n".join("line of eight words here to fill it" for _ in range(80)))]
    chunks = chunk_pages(pages)
    assert len(chunks) > 1 and all(len(c.text.split()) <= MAX_WORDS + 10 for c in chunks)
