from scaffold.agent.retrieval.hybrid_search import reciprocal_rank_fusion
from scaffold.shared.evidence import Passage


def _p(cid: str) -> Passage:
    return Passage(
        chunk_id=cid,
        course_id="c",
        document_id="d",
        document_title="t",
        document_version="v",
        source_url="u",
        page=1,
        section="s",
        text="x",
    )


def test_passage_in_both_lists_ranks_first() -> None:
    fused = reciprocal_rank_fusion([[_p("a"), _p("b")], [_p("b"), _p("c")]], k=60)
    assert [p.chunk_id for p in fused] == ["b", "a", "c"]


def test_weights_let_vector_ranking_dominate() -> None:
    fused = reciprocal_rank_fusion([[_p("a"), _p("b")], [_p("c")]], k=60, weights=[1.0, 0.1])
    assert [p.chunk_id for p in fused][:2] == ["a", "b"]
