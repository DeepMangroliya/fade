"""Tracing setup and the span helper every layer uses, so latency is broken down per step in Phoenix."""

from __future__ import annotations

import logging
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any

from opentelemetry import trace

logger = logging.getLogger(__name__)
TRACER_NAME = "scaffold"


def setup_tracing(endpoint: str, project: str = "scaffold") -> None:
    """Send OpenTelemetry spans, including pydantic-ai's model and tool spans, to Phoenix."""
    from openinference.instrumentation.pydantic_ai import OpenInferenceSpanProcessor
    from phoenix.otel import register

    provider = register(project_name=project, endpoint=endpoint, set_global_tracer_provider=True, batch=True)
    provider.add_span_processor(OpenInferenceSpanProcessor())
    logger.info("tracing to %s", endpoint)


@dataclass
class Timings:
    """Milliseconds per named step of one request; returned to benchmarks and logged."""

    steps: dict[str, float] = field(default_factory=dict)

    @contextmanager
    def step(self, name: str, **attributes: Any) -> Iterator[None]:
        """Time a step and record it as a span with the given attributes."""
        start = time.perf_counter()
        with trace.get_tracer(TRACER_NAME).start_as_current_span(f"scaffold.{name}") as span:
            for key, value in attributes.items():
                span.set_attribute(f"scaffold.{key}", value)
            try:
                yield
            finally:
                self.steps[name] = round((time.perf_counter() - start) * 1000, 1)

    def mark(self, name: str, started: float) -> None:
        """Record time since ``started`` (a ``perf_counter`` value) under ``name``."""
        self.steps[name] = round((time.perf_counter() - started) * 1000, 1)
