"""Collect nodes. Each reads state, does one job, and returns a partial update."""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from langgraph.runtime import Runtime

from workflow_lab.components.text_to_structured_data import (
    TextToStructuredDataInput,
    text_to_structured_data,
)
from workflow_lab.components.web_scraper import WebScraperInput, web_scraper
from workflow_lab.metrics import Metrics

from ..context import USER_AGENT, Context, get_context
from ..models import (
    EVENTS_TABLE,
    REVIEW_QUEUE_TABLE,
    Event,
    EventRow,
    ExtractedEvent,
    ReviewItem,
)
from .cleaning import clean_markdown
from .keys import event_key
from .sources import SOURCES, NewsSource
from .state import CollectState

CACHE_DIR = "cache/extract"  # under the storage root
MIN_CHARS = 500  # listing pages are short; the scraper's default (1500) is for full pages

Node = Callable[[CollectState, Runtime[Context]], dict[str, Any]]


def make_scrape_node(source: NewsSource) -> Node:
    """Node: fetch each of ``source``'s pages, snapshot it, extract its events with the LLM.

    A snapshot from the same run date is reused instead of fetching the page again. A page that
    fails to load is logged in ``errors``; the source's other pages still run.
    """

    def scrape(state: CollectState, runtime: Runtime[Context]) -> dict[str, Any]:
        context = get_context(runtime)
        snapshots: list[str] = []
        rows: list[ExtractedEvent] = []
        review: list[ReviewItem] = []
        errors: list[str] = []
        metrics: list[Metrics] = []
        fetched_before = False

        for page, url in source.pages:
            path = snapshot_path(source, page, context)
            if not context.storage.exists(path):
                if fetched_before:
                    time.sleep(source.crawl_delay_s)  # one page at a time, politely
                fetched_before = True
                fetched = web_scraper(
                    WebScraperInput(
                        url=url,
                        formats=["markdown"],
                        min_chars=MIN_CHARS,
                        user_agent=USER_AGENT,
                        backends=context.scraper_backends,
                    )
                )
                metrics.append(fetched.metrics)
                if not fetched.output.ok:
                    failures = "; ".join(fetched.output.failures)
                    errors.append(f"{source.name}/{page}: {url}: {failures}")
                    continue
                context.storage.write_text(path, clean_markdown(fetched.output.markdown or ""))
            snapshots.append(path)

            extracted = text_to_structured_data(
                TextToStructuredDataInput(
                    text=context.storage.read_text(path),
                    instructions=source.instructions(context.run_date),
                    cache_dir=_local_cache_dir(context.storage_root),
                ),
                row_model=EventRow,
                llm=context.llm,
            )
            metrics.append(extracted.metrics)
            result = extracted.output
            review.extend(
                ReviewItem(
                    source_file=path,
                    item=n,
                    kind=rejected.kind,
                    reason=rejected.reason,
                    raw=rejected.raw,
                    extraction_confidence=rejected.extraction_confidence,
                )
                for n, rejected in enumerate(result.rejected, start=1)
            )
            for extracted in result.rows:
                row = extracted.row
                rows.append(
                    ExtractedEvent(
                        **row.model_dump(),
                        key=event_key(row.company, row.event_type, row.event_date.isoformat()),
                        source=source.name,
                        source_file=path,
                        extraction_confidence=extracted.extraction_confidence,
                        extraction_notes=extracted.extraction_notes,
                    )
                )
        return {
            "snapshots": {source.name: snapshots},
            "extracted": {source.name: rows},
            "review_queue": review,
            "errors": errors,
            "metrics": metrics,
        }

    scrape.__name__ = source.node
    return scrape


def snapshot_path(source: NewsSource, page: str, context: Context) -> str:
    """Where a page's cleaned text is saved, under the storage root: one file per run date."""
    return f"snapshots/news/{source.name}-{page}_{context.run_date.isoformat()}.md"


def merge(state: CollectState, runtime: Runtime[Context]) -> dict[str, Any]:
    """Map every source's rows to events and dedupe by key.

    The same story on several pages or sites becomes one event that lists every source and URL,
    keeps the lowest extraction confidence, and fills gaps (amount, headcount) from any copy.
    """
    events: dict[str, Event] = {}
    extracted = state.get("extracted", {})
    for source in SOURCES:
        for row in extracted.get(source.name, []):
            event = events.get(row.key)
            if event is None:
                events[row.key] = Event(
                    **row.model_dump(
                        include=set(Event.model_fields)
                        - {"sources", "article_urls", "source_files"}
                    ),
                    sources=[source.name],
                    article_urls=[row.article_url],
                    source_files=[row.source_file],
                )
                continue
            event.sources = _union(event.sources, [source.name])
            event.article_urls = _union(event.article_urls, [row.article_url])
            event.source_files = _union(event.source_files, [row.source_file])
            event.extraction_confidence = min(
                event.extraction_confidence, row.extraction_confidence
            )
            if event.amount_usd is None:
                event.amount_usd = row.amount_usd
            if event.employees_affected is None:
                event.employees_affected = row.employees_affected
            event.summary = event.summary or row.summary
            event.counterparty = event.counterparty or row.counterparty
    return {"events": list(events.values())}


def export(state: CollectState, runtime: Runtime[Context]) -> dict[str, Any]:
    """Write the events table and the review queue.

    Events are facts, so they are never removed. An event found again keeps its ``first_seen``,
    and gains any new sources and URLs.
    """
    context = get_context(runtime)
    db, today = context.db, context.run_date
    db.ensure_table(REVIEW_QUEUE_TABLE, ReviewItem, key=["source_file", "item"])
    db.upsert(REVIEW_QUEUE_TABLE, state.get("review_queue", []))

    db.ensure_table(EVENTS_TABLE, Event, key="key")
    previous = {e.key: e for e in db.read(EVENTS_TABLE, Event)}
    rows: list[Event] = []
    for event in state.get("events", []):
        old = previous.get(event.key)
        if old is None:
            rows.append(event.model_copy(update={"first_seen": today}))
            continue
        rows.append(
            event.model_copy(
                update={
                    "first_seen": old.first_seen,
                    "sources": _union(old.sources, event.sources),
                    "article_urls": _union(old.article_urls, event.article_urls),
                    "source_files": _union(old.source_files, event.source_files),
                    "extraction_confidence": min(
                        old.extraction_confidence, event.extraction_confidence
                    ),
                }
            )
        )
    result = db.upsert(EVENTS_TABLE, rows)
    return {"inserted": result.inserted, "updated": result.updated}


def _union(left: list[str], right: list[str]) -> list[str]:
    return left + [x for x in right if x not in left]


def _local_cache_dir(storage_root: str) -> Path | None:
    """The extraction cache lives under a local storage root; no cache for bucket URLs yet."""
    if "://" in storage_root:
        return None
    return Path(storage_root).expanduser() / CACHE_DIR
