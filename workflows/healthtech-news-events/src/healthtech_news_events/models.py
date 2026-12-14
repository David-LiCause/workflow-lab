"""Row models and tables."""

from __future__ import annotations

from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, Field

EVENTS_TABLE = "events"
REVIEW_QUEUE_TABLE = "review_queue"

EventType = Literal["funding", "layoff", "acquisition", "ipo"]


class EventRow(BaseModel):
    """One event reported on a news listing page. Each field's description tells the LLM what to
    extract into it."""

    company: str = Field(
        description="The company the event is about: the one raising money, laying off staff, "
        "being acquired or going public. Its name as written, without 'Inc.' or similar."
    )
    event_type: EventType = Field(
        description="funding (a raise or round), layoff (job cuts or restructuring), "
        "acquisition (a company being bought or merged), or ipo (a listing or IPO filing)."
    )
    event_date: date = Field(
        description="The article's publication date, YYYY-MM-DD. Use the date shown next to the "
        "headline; resolve relative dates ('2 hours ago') from the fetch date given in the "
        "instructions."
    )
    headline: str = Field(description="The article headline, as written.")
    summary: str = Field(
        "", description="One line on the event, using only what the page says about it."
    )
    amount_usd: int | None = Field(
        None,
        description="Money in whole US dollars: the round size for funding, the deal value for "
        "an acquisition, the amount raised for an IPO (e.g. $12M -> 12000000). Null if not given.",
    )
    employees_affected: int | None = Field(
        None, description="Number of jobs cut, for a layoff. Null if not given."
    )
    counterparty: str = Field(
        "",
        description="The acquirer for an acquisition, or the lead or named investors for "
        "funding, semicolon-separated. Empty otherwise.",
    )
    article_url: str = Field(description="The article's full URL, from the link on its headline.")


class ExtractedEvent(EventRow):
    """One event as extracted from one page. Key: see ``event_key``."""

    key: str
    source: str  # the news source's name, e.g. healthcaredive
    source_file: str  # snapshot the row came from, relative to the storage root
    extraction_confidence: float  # 0-1, from the LLM
    extraction_notes: str = ""


class Event(BaseModel):
    """A row of the ``events`` table: Collect's output. Key: ``key``.

    One row per company, event type and day; the same event on several sites merges into one.
    """

    key: str = Field(description="`<normalized company>|<event_type>|<event_date>`.")
    company: str = Field(description="The company the event is about, as first written.")
    event_type: EventType = Field(description="funding, layoff, acquisition or ipo.")
    event_date: date = Field(description="The article's publication date.")
    headline: str = Field(description="Headline of the first article found.")
    summary: str = Field("", description="One line on the event, from the page.")
    amount_usd: int | None = Field(
        None, description="Round size, deal value or IPO amount, in USD; null if not given."
    )
    employees_affected: int | None = Field(
        None, description="Jobs cut, for a layoff; null if not given."
    )
    counterparty: str = Field("", description="Acquirer, or named investors; empty otherwise.")
    sources: list[str] = Field(
        default_factory=list, description="News sources that reported it, e.g. fierce."
    )
    article_urls: list[str] = Field(default_factory=list, description="Every article's URL.")
    source_files: list[str] = Field(
        default_factory=list, description="Page snapshots it came from, under the storage root."
    )
    extraction_confidence: float = Field(description="LLM confidence, 0-1: lowest across copies.")
    first_seen: date | None = Field(None, description="Run date of the first run that found it.")


class ReviewItem(BaseModel):
    """A row that was not loaded, with the reason. Key: ``(source_file, item)``."""

    source_file: str = Field(description="Page snapshot the row came from.")
    item: int = Field(description="1-based position among this file's review items.")
    kind: str = Field(description="validation_error or low_confidence.")
    reason: str = Field(description="Why the row was not loaded.")
    raw: dict[str, Any] | str = Field(description="The row as the LLM returned it.")
    extraction_confidence: float | None = Field(None, description="LLM confidence, 0-1.")
