"""Build the agent-layer services once at startup, from the data-access objects."""

from __future__ import annotations

from dataclasses import dataclass

from scaffold.agent.advisor.advisor_service import Advisor
from scaffold.agent.advisor.data_questions import DataQuestions
from scaffold.agent.advisor.schema_slice import SchemaSlicer
from scaffold.agent.feedback.comparisons import ComparisonMaker
from scaffold.agent.ingestion.pipeline import IngestionPipeline
from scaffold.agent.knowledge.card_drafter import CardDrafter
from scaffold.agent.knowledge.studio import Studio
from scaffold.agent.retrieval.hybrid_search import HybridSearch
from scaffold.agent.surfaces.tutor import build_helper_agent, build_tutor_agent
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
    studio: Studio
    advisor: Advisor
    schema_slicer: SchemaSlicer

    async def prepare(self) -> None:
        """Index anything derived from code, such as the warehouse schema cards."""
        await self.schema_slicer.prepare()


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
    helper = build_helper_agent(settings.model)
    studio = Studio(
        pack=pack,
        cards=data.cards,
        feedback=data.feedback,
        audit=data.audit,
        warehouse=data.warehouse,
        drafter=CardDrafter(helper, data.index),
        comparisons=ComparisonMaker(helper, search),
    )
    slicer = SchemaSlicer(data.schema_index, data.embedder)
    advisor = Advisor(
        agent=helper,
        warehouse=data.warehouse,
        questions=DataQuestions(helper, data.warehouse, slicer),
        outreach=data.outreach,
        audit=data.audit,
    )
    ingestion = IngestionPipeline(data.materials, data.index, data.embedder)
    return AgentServices(pack, search, ingestion, tutor, studio, advisor, slicer)
