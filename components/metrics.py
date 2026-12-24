"""Standard metrics every component returns with its output.

Every public component call returns ``Result[Output]``: the output plus ``Metrics``. Fields that
don't apply are zero (a component that calls no paid service reports ``cost_usd=0.0``).
"""

from __future__ import annotations

from typing import Generic, TypeVar

from pydantic import BaseModel, Field

OutputT = TypeVar("OutputT")


class Metrics(BaseModel):
    """What one component call cost and how long it took."""

    cost_usd: float = Field(0.0, ge=0, description="Total cost of all services called, in USD.")
    duration_s: float = Field(0.0, ge=0, description="Wall-clock time of the call, in seconds.")
    llm_calls: int = Field(0, ge=0, description="Number of LLM requests.")
    input_tokens: int = Field(0, ge=0, description="LLM input tokens, all calls.")
    output_tokens: int = Field(0, ge=0, description="LLM output tokens, all calls.")
    service_calls: dict[str, int] = Field(
        default_factory=dict, description='Requests per outside service, e.g. {"brightdata": 3}.'
    )


class Result(BaseModel, Generic[OutputT]):  # Generic: the package supports Python 3.11
    """A component's output and the metrics for producing it."""

    output: OutputT
    metrics: Metrics
