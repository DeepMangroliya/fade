"""Build the agent-layer services once at startup, from the data-access objects."""

from __future__ import annotations

from dataclasses import dataclass

from scaffold.agent.ingestion.pipeline import IngestionPipeline
from scaffold.agent.retrieval.hybrid_search import HybridSearch
from scaffold.agent.surfaces.tutor import build_tutor_agent
from scaffold.agent.turn.context_loading import ContextLoader
from scaffold.agent.turn.reply_checker import ReplyChecker
from scaffold.agent.turn.tutor_turn import TutorTurn
from scaffold.courses import PACKS
from scaffold.data_access.registration import DataAccess
from scaffold.shared.packs import CoursePack
from scaffold.shared.settings import ScaffoldSettings


@dataclass
class AgentServices:
    pack: CoursePack
    search: HybridSearch
    ingestion: IngestionPipeline
    tutor: TutorTurn


def build_agent_services(settings: ScaffoldSettings, data: DataAccess) -> AgentServices:
    pack = PACKS[settings.course_pack]
    search = HybridSearch(data.index, data.embedder, data.reranker, settings.retrieval)
    tutor = TutorTurn(
        pack=pack,
        agent=build_tutor_agent(settings.model),
        loader=ContextLoader(data.learning, data.cards, search),
        checker=ReplyChecker(data.embedder, settings.pedagogy.leak_similarity),
        learning=data.learning,
        warehouse=data.warehouse,
        pedagogy=settings.pedagogy,
        retrieval=settings.retrieval,
    )
    return AgentServices(pack, search, IngestionPipeline(data.materials, data.index, data.embedder), tutor)
