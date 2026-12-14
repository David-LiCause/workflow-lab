"""Evals for Collect: run the graph on saved listing pages and score the events it writes.

Each case is a listing page in ``cases/`` and the events a careful reader would record from it.
The page is saved as a same-day snapshot, so nothing is fetched; the real model extracts.
Run: `uv run --with pydantic-evals python workflows/healthtech-news-events/evals/eval_collect.py`
Needs Claude credentials (`ant auth login`, or ANTHROPIC_API_KEY in .env).
"""

from __future__ import annotations

import dataclasses
import tempfile
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from pydantic import BaseModel
from pydantic_evals import Case, Dataset, increment_eval_metric
from pydantic_evals.evaluators import Evaluator, EvaluatorContext

from healthtech_news_events.collect.graph import build_graph
from healthtech_news_events.collect.nodes import snapshot_path
from healthtech_news_events.collect.sources import SOURCES
from healthtech_news_events.context import Context
from healthtech_news_events.models import EVENTS_TABLE, Event

CASES_DIR = Path(__file__).with_name("cases")
# One source, one page: the case's page stands in for it, saved as that page's snapshot.
SOURCE = dataclasses.replace(SOURCES[0], pages=(("eval", "https://example.invalid/eval"),))


class EvalInput(BaseModel):
    page: str  # file in cases/
    run_date: date


# Expected output: event key -> the fields to check on it (empty: just that it is found).
Expected = dict[str, dict[str, Any]]

CASES = [
    Case(
        name="mixed_listing",
        inputs=EvalInput(page="mixed_listing.md", run_date=date(2026, 12, 2)),
        expected_output={
            "acme health|funding|2026-12-01": {"amount_usd": 50_000_000},
            "beta care|layoff|2026-11-30": {"employees_affected": 120},
            "gamma analytics|acquisition|2026-11-29": {
                "amount_usd": 300_000_000,
                "counterparty": "Delta Health",
            },
        },
    ),
    Case(
        name="relative_dates",
        inputs=EvalInput(page="relative_dates.md", run_date=date(2026, 12, 2)),
        expected_output={
            "zeta diagnostics|ipo|2026-12-02": {},
            "theta bio|funding|2026-12-01": {"amount_usd": 12_000_000},
        },
    ),
]


@dataclass
class EventsFound(Evaluator):
    """Share of expected events found (recall)."""

    def evaluate(self, ctx: EvaluatorContext) -> float:
        return len(set(ctx.output) & set(ctx.expected_output)) / len(ctx.expected_output)


@dataclass
class NoExtraEvents(Evaluator):
    """Share of found events that were expected (precision): opinion, partnerships, sponsored
    posts and podcasts must be skipped."""

    def evaluate(self, ctx: EvaluatorContext) -> float:
        if not ctx.output:
            return 0.0
        return len(set(ctx.output) & set(ctx.expected_output)) / len(ctx.output)


@dataclass
class FieldsCorrect(Evaluator):
    """Share of expected field values that match, on the events found."""

    def evaluate(self, ctx: EvaluatorContext) -> float:
        checks = [
            ctx.output[key].get(field) == value
            for key, fields in ctx.expected_output.items()
            if key in ctx.output
            for field, value in fields.items()
        ]
        return sum(checks) / len(checks) if checks else 1.0


dataset = Dataset(
    name="collect", cases=CASES, evaluators=[EventsFound(), NoExtraEvents(), FieldsCorrect()]
)


def task(inputs: EvalInput) -> dict[str, dict[str, Any]]:
    """Run Collect on one saved page in a temp folder; return the events written, by key."""
    with tempfile.TemporaryDirectory() as tmp:
        context = Context(
            storage_root=f"{tmp}/storage",
            database_url=f"sqlite:///{tmp}/eval.db",
            run_date=inputs.run_date,
        )
        page = (CASES_DIR / inputs.page).read_text()
        context.storage.write_text(snapshot_path(SOURCE, "eval", context), page)
        state = build_graph([SOURCE]).invoke({}, context=context)
        metrics = state.get("metrics", [])
        increment_eval_metric("cost_usd", sum(m.cost_usd for m in metrics))
        increment_eval_metric("errors", len(state.get("errors", [])))
        return {e.key: e.model_dump(mode="json") for e in context.db.read(EVENTS_TABLE, Event)}


if __name__ == "__main__":
    report = dataset.evaluate_sync(task)
    report.print(include_input=True, include_output=True)
