"""Row models and table names. See ``README.md``."""

from __future__ import annotations

from datetime import date, datetime, time
from typing import Any

from pydantic import BaseModel, Field

EVENTS_TABLE = "events"
REVIEW_QUEUE_TABLE = "review_queue"


class EventRow(BaseModel):
    """One event as the LLM reads it from a calendar page."""

    title: str = Field(min_length=1, description="The event's title, as written.")
    start_date: date = Field(description="The day the event starts, YYYY-MM-DD.")
    start_time: time | None = Field(
        None,
        description="Start time, 24-hour HH:MM, US Eastern. Null if the page gives none or says "
        "the event is all day.",
    )
    end_date: date | None = Field(
        None, description="The day the event ends, if the page gives one. Otherwise null."
    )
    end_time: time | None = Field(
        None, description="End time, 24-hour HH:MM, US Eastern. Null if the page gives none."
    )
    location: str = Field("", description="Venue or address, as written; empty if not given.")
    price: str = Field("", description="Price or 'Free', as written; empty if not given.")
    description: str = Field(
        "", description="The page's description of the event, shortened; empty if none."
    )
    signup_url: str = Field(
        "",
        description="Full URL of the link to the event's own page or its sign-up form; empty if "
        "there is none.",
    )


class Event(BaseModel):
    """A row of the ``events`` table: one showing of one event on one calendar.
    Key: ``(source, title_key, start)``.
    """

    source: str = Field(description="The calendar it came from, e.g. MIT Open Learning.")
    title_key: str = Field(description="The title, lowercased without punctuation.")
    start: datetime = Field(
        description="Start time (stored in UTC); midnight US Eastern when all_day."
    )
    title: str = Field(description="The event's title, as written.")
    source_url: str = Field(description="The page the event was read from.")
    end: datetime | None = Field(None, description="End time; null if not given.")
    all_day: bool = Field(
        False, description="True when there is no start time: all day, or time not listed."
    )
    location: str = Field("", description="Venue or address; empty if not given.")
    price: str = Field("", description="Price as written; empty if not given.")
    description: str = Field("", description="Description; empty if not given.")
    signup_url: str = Field("", description="Event or sign-up page; empty if not given.")
    extraction_confidence: float = Field(
        description="LLM confidence, 0-1; 1 for events parsed from a JSON API."
    )
    first_seen: date | None = Field(None, description="Run date of the first run that found it.")


class ReviewItem(BaseModel):
    """A row that was not loaded, with the reason. Key: ``(source_file, item)``."""

    source_file: str = Field(description="Saved page the row came from.")
    item: int = Field(description="1-based position among this file's review items.")
    source: str = Field(description="The calendar it came from.")
    kind: str = Field(description="validation_error or low_confidence.")
    reason: str = Field(description="Why the row was not loaded.")
    raw: dict[str, Any] | str = Field(description="The row as the LLM or API returned it.")
    extraction_confidence: float | None = Field(None, description="LLM confidence, 0-1.")
