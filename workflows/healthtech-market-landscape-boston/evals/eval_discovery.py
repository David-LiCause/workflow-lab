"""Evals for Discovery: run the graph on saved research reports and score the companies it writes.

Each case is a folder in ``cases/`` holding one report per source (``<source>.md``), and the
companies a careful reader would record from them. VC scraping is left out (no firms), so nothing
is fetched; the real model extracts.
Run: `uv run --with pydantic-evals python \
workflows/healthtech-market-landscape-boston/evals/eval_discovery.py`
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

from healthtech_market_landscape_boston.context import Context
from healthtech_market_landscape_boston.discovery.graph import build_graph
from healthtech_market_landscape_boston.discovery.sources import SOURCES
from healthtech_market_landscape_boston.models import COMPANIES_TABLE, Company

CASES_DIR = Path(__file__).with_name("cases")


class EvalInput(BaseModel):
    reports: str  # folder in cases/
    run_date: date


# Expected output: company key -> the fields to check on it.
CASES = [
    Case(
        name="small_reports",
        inputs=EvalInput(reports="small_reports", run_date=date(2026, 11, 25)),
        expected_output={
            "harborviewhealth.example": {
                "name": "Harborview Health System",
                "archetype": "healthcare_incumbent",
            },
            # look-alike characters in the URL must be restored
            "charlesriverpharma.example": {
                "name": "Charles River Pharma",
                "archetype": "healthcare_incumbent",
            },
            "nimbus/nimbus-health-ai": {"archetype": "big_tech_ai_lab"},
            "orbit-ai/orbit-labs-clinical": {"archetype": "big_tech_ai_lab"},
            # citation marker dropped; unquoted commas in focus don't shift the columns
            "tidewaterdx.example": {"name": "Tidewater Diagnostics", "archetype": "health_tech"},
            "beaconcare.example": {"name": "Beacon Care", "archetype": "health_tech"},
            "name:lumen records": {"name": "Lumen Records", "archetype": "health_tech"},
            # not expected: Quarry Robotics, listed only under "Adjacent"
        },
    ),
]


@dataclass
class CompaniesFound(Evaluator):
    """Share of expected companies found (recall)."""

    def evaluate(self, ctx: EvaluatorContext) -> float:
        return len(set(ctx.output) & set(ctx.expected_output)) / len(ctx.expected_output)


@dataclass
class NoExtraCompanies(Evaluator):
    """Share of companies found that were expected (precision): nothing from the narrative,
    "Adjacent" or "Gaps" sections."""

    def evaluate(self, ctx: EvaluatorContext) -> float:
        if not ctx.output:
            return 0.0
        return len(set(ctx.output) & set(ctx.expected_output)) / len(ctx.output)


@dataclass
class FieldsCorrect(Evaluator):
    """Share of expected field values that match, on the companies found."""

    def evaluate(self, ctx: EvaluatorContext) -> float:
        checks = [
            ctx.output[key].get(field) == value
            for key, fields in ctx.expected_output.items()
            if key in ctx.output
            for field, value in fields.items()
        ]
        return sum(checks) / len(checks) if checks else 1.0


dataset = Dataset(
    name="discovery",
    cases=CASES,
    evaluators=[CompaniesFound(), NoExtraCompanies(), FieldsCorrect()],
)


def task(inputs: EvalInput) -> dict[str, dict[str, Any]]:
    """Run Discovery on one case's reports in a temp folder; return the companies, by key."""
    with tempfile.TemporaryDirectory() as tmp:
        context = Context(
            storage_root=f"{tmp}/storage",
            database_url=f"sqlite:///{tmp}/eval.db",
            run_date=inputs.run_date,
        )
        for source in SOURCES:
            report = (CASES_DIR / inputs.reports / f"{source.name}.md").read_text()
            path = f"research/reports/{source.name}_{inputs.run_date}.md"
            context.storage.write_text(path, report)
        state = build_graph(firms=[]).invoke({}, context=context)
        metrics = state.get("metrics", [])
        increment_eval_metric("cost_usd", sum(m.cost_usd for m in metrics))
        increment_eval_metric("errors", len(state.get("errors", [])))
        rows = context.db.read(COMPANIES_TABLE, Company)
        return {c.key: c.model_dump(mode="json") for c in rows}


if __name__ == "__main__":
    report = dataset.evaluate_sync(task)
    report.print(include_input=True, include_output=True)
