from scaffold.agent.ingestion.normalize import needs_ligature_repair, normalize


def test_bullet_glyphs_become_readable() -> None:
    assert normalize(" strings  immutable") == "• strings → immutable"


def test_broken_ti_ligature_is_repaired_only_when_the_deck_is_affected() -> None:
    deck = " ".join(["dicSonaries funcSon iteraSon"] * 10)
    assert needs_ligature_repair(deck)
    assert normalize("dicSonaries", repair_ligatures=True) == "dictionaries"
    assert not needs_ligature_repair("isSorted is a fine name")
