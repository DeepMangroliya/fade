from scaffold.agent.advisor.schema_slice import expand_with_bridges, render_slice, seed_tables, table_scores
from scaffold.data_access.vectors.schema_index import SchemaCard, ScoredCard


def _card(table: str, column: str = "") -> ScoredCard:
    card_id = f"{table}.{column}" if column else table
    return ScoredCard(SchemaCard(card_id, table, column, card_id), 0.0)


def test_tables_are_credited_with_the_sum_of_their_cards() -> None:
    vector = [_card("attendance", "week"), _card("attendance"), _card("courses")]
    keywords = [_card("courses", "title")]
    scores = table_scores(vector, keywords)
    assert scores["attendance"] > scores["courses"] > 0


def test_weak_tables_do_not_become_seeds() -> None:
    assert seed_tables({"risk_scores": 1.0, "students": 0.5, "eval": 0.1}) == ["risk_scores", "students"]
    assert seed_tables({}) == []


def test_tables_that_share_a_student_id_need_no_bridge() -> None:
    assert expand_with_bridges(["attendance", "risk_scores"]) == ("attendance", "risk_scores")


def test_programs_and_assignments_get_a_linking_table() -> None:
    tables = expand_with_bridges(["programs", "assignments"])
    assert tables[:2] == ("programs", "assignments")
    assert len(tables) == 3


def test_rendered_slice_lists_columns_and_joins() -> None:
    text = render_slice(("students", "risk_scores"))
    assert "TABLE risk_scores" in text and "score FLOAT64" in text
    assert "students.student_id = risk_scores.student_id" in text
    assert "lms_activity" not in text
