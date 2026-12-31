"""Digest nodes. Each reads state, does one job, and returns a partial update."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from langgraph.runtime import Runtime
from pydantic import ValidationError

from clients.llm import BudgetExceededError
from components.email_sender import EmailSenderInput, email_sender
from components.metrics import Metrics

from ..context import RECIPIENT_VAR, Context, get_context
from ..models import EVENTS_TABLE, REVIEW_QUEUE_TABLE, Event, ReviewItem
from .events import in_window, is_weekday_daytime
from .reading import Reading, SourceError, extract_source, scrape_source
from .render import render_digest
from .sources import SOURCES, Source
from .state import DigestState, SourceStatus

Node = Callable[[DigestState, Runtime[Context]], dict[str, Any]]
EVENT_KEY = ["source", "title_key", "start"]


def make_scrape_node(source: Source) -> Node:
    """Node: save ``source``'s page, or reuse today's copy, and pass on only where it is. A failure
    marks only this source unread; the others still run."""

    def scrape(state: DigestState, runtime: Runtime[Context]) -> dict[str, Any]:
        context = get_context(runtime)
        metrics: list[Metrics] = []
        try:
            files = scrape_source(source, context, metrics)
        except Exception as exc:  # noqa: BLE001 - one bad source must not stop the run
            return {
                "pages": {source.name: []},
                "source_events": {source.name: []},  # replaces any left from an earlier run
                "metrics": metrics,
                **_status(source, "scraping", _reason(exc)),
            }
        return {"pages": {source.name: files}, "metrics": metrics}

    scrape.__name__ = source.scrape_node
    return scrape


def make_extract_node(source: Source) -> Node:
    """Node: read ``source``'s saved files and keep the events in the window. Does nothing when
    scraping failed. A failure marks only this source unread. A spent LLM budget stops the run:
    every page needs it."""

    def extract(state: DigestState, runtime: Runtime[Context]) -> dict[str, Any]:
        files = state["pages"][source.name]
        if not files:
            return {}
        context = get_context(runtime)
        reading = Reading()
        reason = ""
        try:
            extract_source(source, context, files, reading)
            if not reading.events and not reading.empty_is_read:
                reason = "no events found on the page"
        except BudgetExceededError:
            raise
        except Exception as exc:  # noqa: BLE001 - one bad source must not stop the run
            reason = _reason(exc)

        events = [e for e in reading.events if in_window(e, context.run_date)]
        if source.weekday_evenings_only:
            events = [e for e in events if not is_weekday_daytime(e)]
        return {
            "source_events": {source.name: events},
            "review_queue": reading.review,
            "metrics": reading.metrics,
            **_status(source, "extraction", reason),
        }

    extract.__name__ = source.extract_node
    return extract


def _reason(exc: Exception) -> str:
    return str(exc) if isinstance(exc, SourceError) else f"{type(exc).__name__}: {exc}"


def _status(source: Source, step: str, reason: str) -> dict[str, Any]:
    """The update saying whether ``source`` was read. ``reason`` is empty when it was; otherwise
    ``step`` is named as what failed."""
    if reason:
        reason = f"{step} failed: {reason}"
    return {
        "sources": {source.name: SourceStatus(read=not reason, reason=reason, url=source.url)},
        "errors": [f"{source.title}: {reason}"] if reason else [],
    }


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


def render(state: DigestState, runtime: Runtime[Context]) -> dict[str, Any]:
    """Build the email from this run's events."""
    context = get_context(runtime)
    digest = render_digest(state.get("events", []), state.get("sources", {}), context.run_date)
    return {"subject": digest.subject, "text": digest.text, "html": digest.html}


def export(state: DigestState, runtime: Runtime[Context]) -> dict[str, Any]:
    """Save the digest, then upsert the events and the review queue. A found-again event keeps its
    ``first_seen``. This runs before sending, so a failed send loses nothing."""
    context = get_context(runtime)
    name = f"digests/digest_{context.run_date.isoformat()}"
    context.storage.write_text(f"{name}.html", state["html"])
    context.storage.write_text(f"{name}.txt", state["text"])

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


def send_email(state: DigestState, runtime: Runtime[Context]) -> dict[str, Any]:
    """Send the digest to the one address in the settings; nothing read from a page can set it."""
    context = get_context(runtime)
    if not context.send_email:
        return {"email_status": "not sent: sending is turned off"}
    if not context.recipient:
        return {"email_status": f"not sent: {RECIPIENT_VAR} is not set"}
    try:
        message = EmailSenderInput(
            to=context.recipient,
            subject=state["subject"],
            text=state["text"],
            html=state["html"],
        )
    except ValidationError:  # its message quotes the value, so it is left out
        reason = f"{RECIPIENT_VAR} must be exactly one email address"
        return {"email_status": f"not sent: {reason}", "errors": [f"email not sent: {reason}"]}

    result = email_sender(message)
    failure = result.output.failure
    return {
        "email_status": "sent" if result.output.ok else f"not sent: {failure}",
        "errors": [] if result.output.ok else [f"email not sent: {failure}"],
        "metrics": [result.metrics],
    }
