"""Evals for text_to_structured_data. Only for components with `requires_evals: true` in README.md.

Scores extraction quality over a set of cases, against the real model. Not run by pytest.
Run: `uv run --with pydantic-evals python -m
workflow_lab.components.text_to_structured_data.evals.eval_text_to_structured_data`
Needs Claude credentials (`ant auth login`, or ANTHROPIC_API_KEY in .env).
"""

from __future__ import annotations

from dataclasses import dataclass

from pydantic import BaseModel, Field
from pydantic_evals import Case, Dataset, increment_eval_metric
from pydantic_evals.evaluators import Evaluator, EvaluatorContext

from workflow_lab.clients.llm import LLM
from workflow_lab.components.text_to_structured_data import (
    TextToStructuredDataInput,
    text_to_structured_data,
)

MODEL = "claude-haiku-5-5"


class Company(BaseModel):
    name: str = Field(description="Company name as written in the text.")
    hq: str | None = Field(None, description="City where the company is headquartered.")
    raised_usd: int | None = Field(
        None, description="Total funding raised, in whole US dollars (e.g. $12M -> 12000000)."
    )


# Cases: real inputs, ideally ones that went wrong before. Add a case for each new failure.
CASES = [
    Case(
        name="markdown_table",
        inputs=(
            "| Company | HQ | Raised |\n| --- | --- | --- |\n"
            "| Acme Health | Boston, MA | $12M Series A |\n"
            "| Beta Care | Austin, TX | $3.5M seed |"
        ),
        expected_output={"Acme Health": 12_000_000, "Beta Care": 3_500_000},
    ),
    Case(
        name="prose",
        inputs=(
            "Boston-based Gamma Labs closed a $40 million Series B on Tuesday. Separately, "
            "Delta Bio, which is based in Cambridge, said it raised $8M last year."
        ),
        expected_output={"Gamma Labs": 40_000_000, "Delta Bio": 8_000_000},
    ),
    Case(
        name="no_companies",
        inputs="The weather in Boston was mild this week, with no notable funding news.",
        expected_output={},
    ),
]


# Evaluators: code checks only; no subjective quality to judge here.
@dataclass
class SameCompanies(Evaluator):
    """Every expected company is found, and nothing else."""

    def evaluate(self, ctx: EvaluatorContext) -> bool:
        found = {name.lower() for name in ctx.output}
        return found == {name.lower() for name in ctx.expected_output}


@dataclass
class FundingCorrect(Evaluator):
    """Share of expected companies whose funding amount is exactly right."""

    def evaluate(self, ctx: EvaluatorContext) -> float:
        if not ctx.expected_output:
            return 1.0
        found = {name.lower(): usd for name, usd in ctx.output.items()}
        right = sum(found.get(name.lower()) == usd for name, usd in ctx.expected_output.items())
        return right / len(ctx.expected_output)


dataset = Dataset(
    name="text_to_structured_data", cases=CASES, evaluators=[SameCompanies(), FundingCorrect()]
)

_llm = None


def task(inputs: str) -> dict[str, int | None]:
    """Extract companies from one case's text: {name: raised_usd}. Records cost and calls."""
    global _llm
    _llm = _llm or LLM(MODEL, max_tokens=4000)
    result = text_to_structured_data(
        TextToStructuredDataInput(text=inputs), row_model=Company, llm=_llm
    )
    increment_eval_metric("llm_calls", result.metrics.llm_calls)
    increment_eval_metric("cost_usd", result.metrics.cost_usd)
    return {r.row.name: r.row.raised_usd for r in result.output.rows}


if __name__ == "__main__":
    report = dataset.evaluate_sync(task)
    report.print(include_input=True, include_output=True)
