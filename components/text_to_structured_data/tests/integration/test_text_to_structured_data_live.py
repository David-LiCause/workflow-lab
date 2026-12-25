"""Integration tests for text_to_structured_data.

Talks to the Claude API (cheapest model, ~3 calls in total); checks structure and key facts, not
exact wording.
Run, from the component folder: `uv run pytest -m integration tests/integration`
Needs Claude credentials: `ant auth login` (local), or ANTHROPIC_API_KEY in .env (unattended runs).
The `require_anthropic_credentials` fixture fails the test if neither is available.
"""

from __future__ import annotations

import pytest
from pydantic import BaseModel, Field

from clients.llm import LLM, Message
from components.metrics import Result
from components.text_to_structured_data import (
    TextToStructuredDataInput,
    TextToStructuredDataOutput,
    text_to_structured_data,
)
from components.text_to_structured_data.text_to_structured_data import (
    split_into_chunks,
)

pytestmark = pytest.mark.integration

MODEL = "claude-haiku-5-5"  # cheapest current model

TABLE = """\
| Company | HQ | Raised |
| --- | --- | --- |
| Acme Health | Boston, MA | $12M Series A |
| Beta Care | Austin, TX | $3.5M seed |
| Gamma Labs | Denver, CO | $40M Series B |
"""
EXPECTED = {"acme health", "beta care", "gamma labs"}
INSTRUCTIONS = "One row per company in the table."


class Company(BaseModel):
    name: str = Field(description="Company name as written in the text.")
    hq: str | None = Field(None, description="City where the company is headquartered.")


class CountingLLM:
    """Wraps a real LLM and counts structured calls."""

    def __init__(self, inner: LLM) -> None:
        self.inner = inner
        self.model = inner.model
        self.calls = 0

    def complete(self, messages: list[Message], *, usage=None) -> Message:
        return self.inner.complete(messages, usage=usage)

    def complete_structured(self, messages, schema, *, usage=None):
        self.calls += 1
        return self.inner.complete_structured(messages, schema, usage=usage)


def call(llm, **kwargs) -> Result[TextToStructuredDataOutput[Company]]:
    input = TextToStructuredDataInput(text=TABLE, instructions=INSTRUCTIONS, **kwargs)
    return text_to_structured_data(input, row_model=Company, llm=llm)


def run(llm, **kwargs) -> TextToStructuredDataOutput[Company]:
    return call(llm, **kwargs).output


def names(result) -> set[str]:
    return {r.row.name.strip().lower() for r in result.rows}


_BASELINE: dict = {}  # filled once per run so the plain and cache tests share one API call


@pytest.fixture
def llm(require_anthropic_credentials) -> CountingLLM:
    return CountingLLM(LLM(MODEL, max_tokens=4000))


@pytest.fixture
def baseline(llm, tmp_path_factory) -> dict:
    """The plain extraction with a cache dir: the run's only API call for the single-chunk case."""
    if not _BASELINE:
        cache = tmp_path_factory.mktemp("cache")
        first = call(llm, cache_dir=cache)
        _BASELINE.update(cache=cache, result=first.output, metrics=first.metrics)
        _BASELINE["calls"] = llm.calls
    return _BASELINE


def test_extracts_three_known_companies(baseline):
    result = baseline["result"]

    assert names(result) == EXPECTED
    assert result.rejected == []
    assert all(0 <= r.extraction_confidence <= 1 for r in result.rows)
    assert all(isinstance(r.row, Company) for r in result.rows)
    assert baseline["calls"] == 1
    assert baseline["metrics"].input_tokens > 0
    assert baseline["metrics"].output_tokens > 0
    assert baseline["metrics"].cost_usd > 0


def test_multi_chunk_gives_same_companies(llm):
    max_chars = 100  # header + first row in chunk one; the other rows in chunk two
    assert len(split_into_chunks(TABLE, max_chars)) >= 2

    result = run(llm, max_chunk_chars=max_chars)

    assert names(result) == EXPECTED
    assert llm.calls >= 2


def test_cache_hit_makes_no_api_call(llm, baseline):
    second = run(llm, cache_dir=baseline["cache"])

    assert llm.calls == 0  # served from the cache the baseline call wrote
    assert second == baseline["result"]
