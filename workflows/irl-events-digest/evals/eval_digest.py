"""Evals for digest: run the graph on 10 saved calendars and score the events it saves.

The calendars and their known answers are in ``calendars.py``, and how a saved event is matched to
a known one is in ``scoring.py``. Each page is saved as that source's page for the run date, so
the scrape step reuses it and nothing is fetched; the extract step uses the real model.
Run: `uv run --with pydantic-evals python workflows/irl-events-digest/evals/eval_digest.py`
Needs OPENROUTER_API_KEY in .env.
"""

from __future__ import annotations

import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from pydantic_evals import Case, Dataset, increment_eval_metric
from pydantic_evals.evaluators import Evaluator, EvaluatorContext

from irl_events_digest.context import EASTERN, Context
from irl_events_digest.digest.events import title_key
from irl_events_digest.digest.graph import build_graph
from irl_events_digest.digest.sources import SOURCES
from irl_events_digest.models import EVENTS_TABLE, Event

sys.path.insert(0, str(Path(__file__).parent))  # `make evals` doesn't add this folder
import scoring  # noqa: E402
from calendars import CALENDARS, Calendar  # noqa: E402

NO_EVENTS = "extraction failed: no events found on the page"  # the reason the workflow gives


def _score(value: float | None) -> float | dict:
    """No score at all, rather than 0, when there is nothing to measure."""
    return {} if value is None else value


@dataclass
class EventsFound(Evaluator):
    """Share of the calendar's events found."""

    def evaluate(self, ctx: EvaluatorContext) -> float | dict:
        return _score(scoring.events_found(ctx.output, ctx.expected_output))


@dataclass
class NoExtraEvents(Evaluator):
    """Share of the saved events that are on the calendar, in the right week."""

    def evaluate(self, ctx: EvaluatorContext) -> float | dict:
        return _score(scoring.no_extra_events(ctx.output, ctx.expected_output))


@dataclass
class DateAndTimeCorrect(Evaluator):
    """Share of the events found with the right date and start time."""

    def evaluate(self, ctx: EvaluatorContext) -> float | dict:
        return _score(scoring.date_and_time_correct(ctx.output, ctx.expected_output))


@dataclass
class NoDuplicates(Evaluator):
    """No event is saved twice."""

    def evaluate(self, ctx: EvaluatorContext) -> bool:
        return scoring.no_duplicates(ctx.output)


dataset = Dataset(
    name="digest",
    cases=[
        Case(
            name=calendar.source,
            inputs=calendar,
            expected_output=[(title_key(title), start) for title, start in calendar.events],
        )
        for calendar in CALENDARS
    ],
    evaluators=[EventsFound(), NoExtraEvents(), DateAndTimeCorrect(), NoDuplicates()],
)


def task(calendar: Calendar) -> list[scoring.Row]:
    """Run the graph on one saved calendar in a temp folder; return the events saved."""
    source = next(s for s in SOURCES if s.name == calendar.source)
    with tempfile.TemporaryDirectory() as tmp:
        context = Context(
            storage_root=f"{tmp}/storage",
            database_url=f"sqlite:///{tmp}/eval.db",
            run_date=calendar.run_date,
            send_email=False,
        )
        path = f"pages/{source.name}_{calendar.run_date.isoformat()}.md"
        context.storage.write_text(path, calendar.page)
        state = build_graph([source]).invoke({}, context=context)
        increment_eval_metric("cost_usd", sum(m.cost_usd for m in state.get("metrics", [])))
        status = state["sources"][source.name]
        if not status["read"] and status["reason"] != NO_EVENTS:
            raise RuntimeError(status["reason"])  # e.g. no credentials: a crash, not a low score
        return [_row(event) for event in context.database.read(EVENTS_TABLE, Event)]


def _row(event: Event) -> scoring.Row:
    start = event.start.astimezone(EASTERN)
    return event.title_key, f"{start:%Y-%m-%d}" if event.all_day else f"{start:%Y-%m-%d %H:%M}"


if __name__ == "__main__":
    report = dataset.evaluate_sync(task)
    report.print(include_input=False, include_output=True)
