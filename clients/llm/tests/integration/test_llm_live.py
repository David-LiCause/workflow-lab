"""Integration tests for LLM.

Talks to the Claude API (cheapest model, 2 short calls); checks structure, not exact wording.
Run, from the client folder: `uv run pytest -m integration tests/integration`
Needs Claude credentials: `ant auth login` (local), or ANTHROPIC_API_KEY in .env (unattended runs).
The `require_anthropic_credentials` fixture fails the test if neither is available.
"""

from __future__ import annotations

import pytest
from pydantic import BaseModel

from clients.llm import LLM, Message, Usage

pytestmark = pytest.mark.integration

MODEL = "claude-haiku-5-5"  # cheapest current model


class Capital(BaseModel):
    country: str
    capital: str


@pytest.fixture
def llm(require_anthropic_credentials) -> LLM:
    return LLM(MODEL, max_tokens=1000)


def assert_counted(usage: Usage) -> None:
    assert usage.input_tokens > 0
    assert usage.output_tokens > 0
    assert usage.cost_usd > 0


def test_complete_returns_text(llm):
    usage = Usage()
    reply = llm.complete(
        [
            Message(role="system", content="Answer in one word."),
            Message(role="user", content="What is the capital of France?"),
        ],
        usage=usage,
    )

    assert reply.role == "assistant"
    assert "paris" in reply.content.lower()
    assert_counted(usage)


def test_complete_structured_returns_schema_instance(llm):
    usage = Usage()
    result = llm.complete_structured(
        [
            Message(
                role="user", content="What is the capital of Japan? Fill in country and capital."
            )
        ],
        Capital,
        usage=usage,
    )

    assert isinstance(result, Capital)
    assert result.country.lower() == "japan"
    assert result.capital.lower() == "tokyo"
    assert_counted(usage)
