"""Parsing the WordPress events API (The Events Calendar) that Venture Lane publishes."""

from __future__ import annotations

import html
import json
import re
from datetime import UTC, date, datetime, timedelta
from typing import Any

from ..context import EASTERN
from ..models import Event
from .events import WINDOW_DAYS, eastern, title_key, web_url
from .sources import VENTURE_LANE_VENUE

_TIME = "%Y-%m-%d %H:%M:%S"


def page_url(base: str, run_date: date, page: int) -> str:
    end = run_date + timedelta(days=WINDOW_DAYS)
    return f"{base}&start_date={run_date.isoformat()}&end_date={end.isoformat()}&page={page}"


def parse_response(markdown: str) -> tuple[list[dict[str, Any]], int]:
    """``(events, total_pages)`` from the response, which ``web_scraper`` wraps in a Markdown
    code fence. Raises ``ValueError`` if it isn't the API's JSON."""
    start, end = markdown.find("{"), markdown.rfind("}")
    data = json.loads(markdown[start : end + 1], strict=False) if 0 <= start < end else None
    if not isinstance(data, dict) or not isinstance(data.get("events"), list):
        raise ValueError("response is not the events API's JSON")
    return data["events"], int(data.get("total_pages") or 0)


def to_event(item: dict[str, Any], source: str) -> Event:
    """One API event. Raises ``KeyError`` or ``ValueError`` when the title or start is unusable."""
    title = _text(item["title"])
    if not title:
        raise ValueError("event has no title")
    all_day = bool(item.get("all_day"))
    if all_day:
        start = eastern(datetime.strptime(item["start_date"], _TIME).date())
        end = None
        if item.get("end_date"):
            end = eastern(datetime.strptime(item["end_date"], _TIME).date())
    else:
        start = _from_utc(item["utc_start_date"])
        end = _from_utc(item["utc_end_date"]) if item.get("utc_end_date") else None
    url = web_url(item.get("url") or "", "https://theventurelane.com/")
    return Event(
        source=source,
        title_key=title_key(title),
        start=start,
        title=title,
        source_url=url or "https://theventurelane.com/programs-events/",
        end=end,
        all_day=all_day,
        location=VENTURE_LANE_VENUE,
        price=_text(item.get("cost") or ""),
        description=_text(item.get("description") or ""),
        signup_url=web_url(item.get("website") or "", "https://theventurelane.com/") or url,
        extraction_confidence=1.0,
    )


def _from_utc(value: str) -> datetime:
    return datetime.strptime(value, _TIME).replace(tzinfo=UTC).astimezone(EASTERN)


def _text(value: str) -> str:
    """Plain text from a field that may hold HTML."""
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", value)).split())
