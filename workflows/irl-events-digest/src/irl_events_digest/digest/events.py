"""Turning rows into events: times, the date window, titles, links and page cleanup."""

from __future__ import annotations

import re
import unicodedata
from datetime import date, datetime, time, timedelta
from urllib.parse import urljoin, urlsplit

from ..context import EASTERN
from ..models import Event, EventRow

WINDOW_DAYS = 7  # after today: the window is today through today + 7
EVENING = time(16, 0)

_IMAGE = re.compile(r"!\[(?:\\.|[^\]\\])*\]\((?:\\.|[^)\\])*\)")
_EMPTY_LINK = re.compile(r"\[\s*\]\((?:\\.|[^)\\])*\)")


def clean_markdown(markdown: str) -> str:
    """Drop images and empty links, to cut what the LLM reads. An empty link (often around a
    card's picture) becomes a line break, so a listing on one huge line can still be chunked."""
    text = _IMAGE.sub("", markdown)
    text = _EMPTY_LINK.sub("\n", text)
    text = re.sub(r"[ \t]+\n", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def title_key(title: str) -> str:
    """``"AI & Society: Night!"`` -> ``"ai society night"``."""
    text = unicodedata.normalize("NFKC", title).casefold()
    return " ".join(re.sub(r"[^\w\s]", " ", text).split()) or text.strip()


def web_url(url: str, base: str) -> str:
    """``url`` made absolute against ``base``; empty unless the result is http or https."""
    if not url.strip():
        return ""
    absolute = urljoin(base, url.strip())
    return absolute if urlsplit(absolute).scheme in ("http", "https") else ""


def eastern(day: date, at: time | None = None) -> datetime:
    return datetime.combine(day, (at or time()).replace(tzinfo=None), EASTERN)


def event_from_row(
    row: EventRow, *, source: str, source_url: str, extraction_confidence: float
) -> Event:
    """An event from an extracted row. A missing time or end stays missing."""
    all_day = row.start_time is None
    start = eastern(row.start_date, row.start_time)
    end = None
    if not all_day and row.end_time is not None:
        end = eastern(row.end_date or row.start_date, row.end_time)
        if end < start:  # "9 PM to 1 AM"
            end = end + timedelta(days=1) if row.end_date is None else None
    elif all_day and row.end_date is not None and row.end_date >= row.start_date:
        end = eastern(row.end_date)
    return Event(
        source=source,
        title_key=title_key(row.title),
        start=start,
        title=row.title.strip(),
        source_url=source_url,
        end=end,
        all_day=all_day,
        location=row.location,
        price=row.price,
        description=row.description,
        signup_url=web_url(row.signup_url, source_url),
        extraction_confidence=extraction_confidence,
    )


def in_window(event: Event, run_date: date) -> bool:
    """True when the event starts from ``run_date`` through ``run_date`` + 7, in Eastern time."""
    day = event.start.astimezone(EASTERN).date()
    return run_date <= day <= run_date + timedelta(days=WINDOW_DAYS)


def is_weekday_daytime(event: Event) -> bool:
    """A Monday-Friday event that starts before 4 PM. All-day events have no start time, so no."""
    start = event.start.astimezone(EASTERN)
    return not event.all_day and start.weekday() < 5 and start.time() < EVENING
