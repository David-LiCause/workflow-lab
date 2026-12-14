"""Evals for the digest: run the graph on a saved arXiv feed and score the papers it writes.

Each case is a feed in ``cases/`` and what a careful reader would record for each paper. The feed
is saved as the run date's feed, so nothing is fetched; the real model extracts.
Run: `uv run --with pydantic-evals python workflows/health-ai-research-digest/evals/eval_digest.py`
Needs Claude credentials (`ant auth login`, or ANTHROPIC_API_KEY in .env).
"""

from __future__ import annotations

import tempfile
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from pydantic import BaseModel
from pydantic_evals import Case, Dataset, increment_eval_metric
from pydantic_evals.evaluators import Evaluator, EvaluatorContext

from health_ai_research_digest.context import Context
from health_ai_research_digest.digest.graph import graph
from health_ai_research_digest.models import PAPERS_TABLE, PaperRow

CASES_DIR = Path(__file__).with_name("cases")


class EvalInput(BaseModel):
    feed: str  # file in cases/
    run_date: date


# Expected output: arxiv_id -> the fields to check on its row.
CASES = [
    Case(
        name="mixed_feed",
        inputs=EvalInput(feed="mixed_feed.xml", run_date=date(2026, 12, 1)),
        expected_output={
            "2612.10001": {
                "is_health_ai": True,
                "clinical_area": "radiology",
                "data_modality": "imaging",
            },
            "2612.10002": {"is_health_ai": False},  # "patient" in a non-medical sense
            "2612.10003": {"is_health_ai": True, "data_modality": "clinical_text"},
            "2612.10004": {"is_health_ai": True, "data_modality": "ehr_structured"},
            "2612.10005": {"is_health_ai": False},  # "health" of GPU clusters
        },
    ),
]


@dataclass
class EveryPaperHasARow(Evaluator):
    """Share of the feed's papers written to ``papers`` (the rest went to the review queue)."""

    def evaluate(self, ctx: EvaluatorContext) -> float:
        return len(set(ctx.output) & set(ctx.expected_output)) / len(ctx.expected_output)


@dataclass
class HealthAICorrect(Evaluator):
    """Share of papers classified correctly as health AI or not."""

    def evaluate(self, ctx: EvaluatorContext) -> float:
        checks = [
            ctx.output.get(arxiv_id, {}).get("is_health_ai") == fields["is_health_ai"]
            for arxiv_id, fields in ctx.expected_output.items()
        ]
        return sum(checks) / len(checks)


@dataclass
class FieldsCorrect(Evaluator):
    """Share of the other expected fields that match (clinical area lowercased)."""

    def evaluate(self, ctx: EvaluatorContext) -> float:
        checks = [
            str(ctx.output[arxiv_id].get(field, "")).strip().lower() == value
            for arxiv_id, fields in ctx.expected_output.items()
            if arxiv_id in ctx.output
            for field, value in fields.items()
            if field != "is_health_ai"
        ]
        return sum(checks) / len(checks) if checks else 1.0


dataset = Dataset(
    name="digest",
    cases=CASES,
    evaluators=[EveryPaperHasARow(), HealthAICorrect(), FieldsCorrect()],
)


def task(inputs: EvalInput) -> dict[str, dict[str, Any]]:
    """Run the digest on one saved feed in a temp folder; return the papers written, by ID."""
    with tempfile.TemporaryDirectory() as tmp:
        context = Context(
            storage_root=f"{tmp}/storage",
            database_url=f"sqlite:///{tmp}/eval.db",
            run_date=inputs.run_date,
        )
        feed = (CASES_DIR / inputs.feed).read_text()
        context.storage.write_text(f"feeds/arxiv_{inputs.run_date}.xml", feed)
        state = graph.invoke({}, context=context)
        metrics = state.get("metrics", [])
        increment_eval_metric("cost_usd", sum(m.cost_usd for m in metrics))
        increment_eval_metric("errors", len(state.get("errors", [])))
        rows = context.db.read(PAPERS_TABLE, PaperRow)
        return {r.arxiv_id: r.model_dump(mode="json") for r in rows}


if __name__ == "__main__":
    report = dataset.evaluate_sync(task)
    report.print(include_input=True, include_output=True)
