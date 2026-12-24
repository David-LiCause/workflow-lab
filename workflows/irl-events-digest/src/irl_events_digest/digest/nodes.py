"""Digest nodes. Each reads state, does one job, and returns a partial update."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from langgraph.runtime import Runtime

from ..context import Context, get_context
from ..models import EVENTS_TABLE, REVIEW_QUEUE_TABLE, Event, ReviewItem
from .events import in_window, is_weekday_daytime
from .reading import Reading, SourceError, read_source
from .sources import SOURCES, Source
from .state import DigestState, SourceStatus

Node = Callable[[DigestState, Runtime[Context]], dict[str, Any]]
EVENT_KEY = ["source", "title_key", "start"]


def make_scrape_node(source: Source) -> Node:
    """Node: read ``source`` and keep its events in the window. Any failure marks only this
    source unread; the others still run."""

    def scrape(state: DigestState, runtime: Runtime[Context]) -> dict[str, Any]:
        context = get_context(runtime)
        reading = Reading()
        reason = ""
        try:
            read_source(source, context, reading)
            if not reading.events and not reading.empty_is_read:
                reason = "no events found on the page"
        except SourceError as exc:
            reason = str(exc)
        except Exception as exc:  # noqa: BLE001 - one bad source must not stop the run
            reason = f"{type(exc).__name__}: {exc}"

        events = [e for e in reading.events if in_window(e, context.run_date)]
        if source.weekday_evenings_only:
            events = [e for e in events if not is_weekday_daytime(e)]
        status = SourceStatus(read=not reason, reason=reason, url=source.url)
        return {
            "source_events": {source.name: events},
            "sources": {source.name: status},
            "review_queue": reading.review,
            "errors": [f"{source.title}: {reason}"] if reason else [],
            "metrics": reading.metrics,
        }

    scrape.__name__ = source.node
    return scrape


def merge(state: DigestState, runtime: Runtime[Context]) -> dict[str, Any]:
    """Join the sources' events, one per key; a repeat fills gaps and lowers confidence."""
    events: dict[tuple, Event] = {}
    by_source = state.get("source_events", {})
    for name in [s.name for s in SOURCES]:
        for event in by_source.get(name, []):
            key = (event.source, event.title_key, event.start)
            first = events.get(key)
            if first is None:
                events[key] = event.model_copy()
                continue
            for field in ("end", "location", "price", "description", "signup_url"):
                if not getattr(first, field):
                    setattr(first, field, getattr(event, field))
            first.extraction_confidence = min(
                first.extraction_confidence, event.extraction_confidence
            )
    return {"events": sorted(events.values(), key=lambda e: (e.start, e.source, e.title_key))}


def export(state: DigestState, runtime: Runtime[Context]) -> dict[str, Any]:
    """Upsert the events and the review queue. A found-again event keeps its ``first_seen``."""
    context = get_context(runtime)
    database = context.database
    database.ensure_table(REVIEW_QUEUE_TABLE, ReviewItem, key=["source_file", "item"])
    database.upsert(REVIEW_QUEUE_TABLE, state.get("review_queue", []))

    database.ensure_table(EVENTS_TABLE, Event, key=EVENT_KEY)
    first_seen = {
        (e.source, e.title_key, e.start): e.first_seen for e in database.read(EVENTS_TABLE, Event)
    }
    rows = [
        e.model_copy(
            update={
                "first_seen": first_seen.get((e.source, e.title_key, e.start)) or context.run_date
            }
        )
        for e in state.get("events", [])
    ]
    result = database.upsert(EVENTS_TABLE, rows)
    return {"inserted": result.inserted, "updated": result.updated}
