"""Evals for digest: run the graph on saved page excerpts and score the events it writes.

Each case is an excerpt of one calendar's page in ``cases/`` (saved 2026-12-24) and the events in
its window. The excerpt is saved as that source's page for the run date, so nothing is fetched;
the real model extracts.
Run: `uv run --with pydantic-evals python workflows/irl-events-digest/evals/eval_digest.py`
Needs Claude credentials (`ant auth login`, or ANTHROPIC_API_KEY in .env).
"""

from __future__ import annotations

import tempfile
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from pydantic import BaseModel
from pydantic_evals import Case, Dataset, increment_eval_metric
from pydantic_evals.evaluators import Evaluator, EvaluatorContext

from irl_events_digest.context import EASTERN, Context
from irl_events_digest.digest.events import title_key
from irl_events_digest.digest.graph import build_graph
from irl_events_digest.digest.sources import SOURCES
from irl_events_digest.models import EVENTS_TABLE, Event

CASES_DIR = Path(__file__).with_name("cases")


class EvalInput(BaseModel):
    source: str  # Source.name; the excerpt is cases/<source>.md
    run_date: date


# Expected output and task output: (title key, start). Start is "YYYY-MM-DD HH:MM" in Eastern
# time, or "YYYY-MM-DD" for an event with no listed time.
Rows = list[tuple[str, str]]


def expected(*rows: tuple[str, str]) -> Rows:
    return [(title_key(title), start) for title, start in rows]


CASES = [
    Case(
        name="amc_boston",  # many events on one line each, one before the window
        inputs=EvalInput(source="amc_boston", run_date=date(2026, 12, 24)),
        expected_output=expected(
            (
                'Blue Hills "Peak Bagging" Hike, Blue Hills Reservation, Milton/Canton',
                "2026-12-26 10:00",
            ),
            ("Winter Trail Trace the Blue Hills - W4TT", "2026-12-26 09:45"),
            ("Explore the High Reservoir Section of the Fells", "2026-12-26 13:30"),
            ("Winter Trail Trace the Blue Hills - W3TT", "2026-12-26 09:45"),
            ("WHP: Mt Roberts", "2026-12-27"),
            ("Chocorua via Champney Falls", "2026-12-27 08:30"),
        ),
    ),
    Case(
        name="mit_open_learning",  # dates with no time
        inputs=EvalInput(source="mit_open_learning", run_date=date(2027, 1, 6)),
        expected_output=expected(
            ("Inside the Deploying AI Online Course", "2027-01-06"),
            ("Inside the MIT xPRO Systems Engineering Online Certificate Program", "2027-01-07"),
            ("Inside MIT xPRO's online Quantum Computing Certificate Program", "2027-01-13"),
        ),
    ),
    Case(
        name="berkman_klein",  # date on the line above the title; later listings are older
        inputs=EvalInput(source="berkman_klein", run_date=date(2026, 12, 8)),
        expected_output=expected(
            ("Thinking Like a Rogue Agent", "2026-12-14 12:20"),
            (
                "Sacred and/or Synthetic? AI, Spirituality, and the Search for Meaning",
                "2026-12-08 17:00",
            ),
        ),
    ),
]


@dataclass
class EventsFound(Evaluator):
    """Share of expected events found, by title."""

    def evaluate(self, ctx: EvaluatorContext) -> float:
        found = {title for title, _ in ctx.output}
        return sum(title in found for title, _ in ctx.expected_output) / len(ctx.expected_output)


@dataclass
class DateAndTimeCorrect(Evaluator):
    """Share of the expected events found whose date and time are right."""

    def evaluate(self, ctx: EvaluatorContext) -> float:
        titles = {title for title, _ in ctx.output}
        found = [row for row in ctx.expected_output if row[0] in titles]
        rows = {tuple(row) for row in ctx.output}
        return sum(tuple(row) in rows for row in found) / len(found) if found else 0.0


@dataclass
class NoDuplicates(Evaluator):
    """No title appears twice on one day (these excerpts have no repeat showings)."""

    def evaluate(self, ctx: EvaluatorContext) -> bool:
        days = [(title, start[:10]) for title, start in ctx.output]
        return len(days) == len(set(days))


dataset = Dataset(
    name="digest",
    cases=CASES,
    evaluators=[EventsFound(), DateAndTimeCorrect(), NoDuplicates()],
)


def task(inputs: EvalInput) -> Rows:
    """Run the graph on one source's excerpt in a temp folder; return the events written."""
    source = next(s for s in SOURCES if s.name == inputs.source)
    with tempfile.TemporaryDirectory() as tmp:
        context = Context(
            storage_root=f"{tmp}/storage",
            database_url=f"sqlite:///{tmp}/eval.db",
            run_date=inputs.run_date,
            send_email=False,
        )
        page = (CASES_DIR / f"{source.name}.md").read_text()
        context.storage.write_text(f"pages/{source.name}_{inputs.run_date.isoformat()}.md", page)
        state = build_graph([source]).invoke({}, context=context)
        metrics = state.get("metrics", [])
        increment_eval_metric("cost_usd", sum(m.cost_usd for m in metrics))
        increment_eval_metric("errors", len(state.get("errors", [])))
        rows = []
        for event in context.database.read(EVENTS_TABLE, Event):
            start = event.start.astimezone(EASTERN)
            rows.append(
                (event.title_key, f"{start:%Y-%m-%d}" if event.all_day else f"{start:%F %H:%M}")
            )
        return rows


if __name__ == "__main__":
    report = dataset.evaluate_sync(task)
    report.print(include_input=True, include_output=True)
