"""The tutor's model wiring: one pydantic-ai agent with no tools, fed retrieved sources in its prompt."""

from __future__ import annotations

from pydantic_ai import Agent
from pydantic_ai.models import Model
from pydantic_ai.models.anthropic import AnthropicModel
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.ollama import OllamaProvider
from pydantic_ai.settings import ModelSettings

from scaffold.agent.prompts.tutor import SYSTEM
from scaffold.shared.settings import ModelCfg


def build_model(cfg: ModelCfg, name: str) -> Model:
    if cfg.provider == "anthropic":
        return AnthropicModel(name)
    return OpenAIChatModel(name, provider=OllamaProvider(base_url=cfg.ollama_url))


def build_tutor_agent(cfg: ModelCfg) -> Agent[None, str]:
    # Low temperature keeps the hint ladder's wording steady across runs; this is teaching, not brainstorming.
    settings = ModelSettings(max_tokens=cfg.max_tokens, temperature=0.3, timeout=cfg.timeout_s)
    return Agent(
        build_model(cfg, cfg.tutor), instructions=SYSTEM, model_settings=settings, name="scaffold-tutor"
    )


def build_helper_agent(cfg: ModelCfg) -> Agent[None, str]:
    """The background writer for card drafts, comparisons, SQL and outreach; never student-facing in real time."""
    settings = ModelSettings(max_tokens=cfg.max_tokens, temperature=0.2, timeout=cfg.timeout_s)
    return Agent(build_model(cfg, cfg.helper), model_settings=settings, name="scaffold-helper")
