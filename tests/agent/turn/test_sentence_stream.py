from scaffold.agent.turn.sentence_stream import SentenceBuffer


def test_releases_complete_sentences_and_keeps_the_rest() -> None:
    buffer = SentenceBuffer()
    assert buffer.feed("Loops repeat. They st") == ["Loops repeat. "]
    assert buffer.feed("op when false.") == []
    assert buffer.flush() == "They stop when false."


def test_code_blocks_are_released_whole() -> None:
    buffer = SentenceBuffer()
    assert buffer.feed("Look:\n```python\nx = 1.\n") == ["Look:\n"]
    assert buffer.feed("print(x)\n```\nDone. ") == ["```python\nx = 1.\nprint(x)\n```\n", "Done. "]


def test_inline_code_is_not_split_on_its_punctuation() -> None:
    buffer = SentenceBuffer()
    assert buffer.feed("Initially `d` is `{'a': 1. 'b': 2}` here. Next") == [
        "Initially `d` is `{'a': 1. 'b': 2}` here. "
    ]
