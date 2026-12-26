"""The digest email: subject, plain text and HTML. The layout is ported from the old routine's
``build_digest.py``. All event text comes from web pages, so it is escaped in the HTML, and only
http and https links are used."""

from __future__ import annotations

import html
import itertools
from collections.abc import Mapping
from datetime import date, datetime, timedelta
from typing import NamedTuple
from urllib.parse import quote, urlencode

from ..context import EASTERN
from ..models import Event
from .events import web_url
from .sources import SOURCES
from .state import SourceStatus

SUBJECT_TAG = "[IRL Events Digest]"
NO_TODAY = "No events found for today."
NO_LATER = "No events found for the rest of the week."
UNREAD_HEADING = "Could not check automatically — please visit these manually:"
DEFAULT_LENGTH = timedelta(hours=2)  # for the calendar, when no end time is given

FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"
BG, CARD, BORDER = "#f4f4f7", "#ffffff", "#e5e7eb"
TEXT, MUTED, ACCENT = "#1f2937", "#6b7280", "#2563eb"
WARN_BG, WARN_BORDER, WARN_TEXT = "#fffbeb", "#fde68a", "#92400e"
CARD_STYLE = (
    f"background-color:{CARD};border:1px solid {BORDER};border-radius:8px;padding:20px;"
    "margin-bottom:16px;"
)
BUTTON_STYLE = (
    "display:inline-block;text-decoration:none;padding:9px 18px;border-radius:6px;"
    f"font-size:14px;font-weight:600;border:1px solid {ACCENT};margin-right:8px;"
)


class Digest(NamedTuple):
    subject: str
    text: str
    html: str


def _day(event: Event) -> date:
    return event.start.astimezone(EASTERN).date()


def _day_header(day: date) -> str:
    return f"{day:%A, %b %d}"


def _clock(at: datetime) -> str:
    return f"{at.hour % 12 or 12}:{at:%M %p}"


def _end(event: Event) -> datetime | None:
    """The end in Eastern time, if one was given that is after the start."""
    if event.end is None or event.end <= event.start:
        return None
    return event.end.astimezone(EASTERN)


def _times(event: Event) -> str:
    """ "6:00 PM - 8:00 PM"; empty for an event with no listed time."""
    if event.all_day:
        return ""
    start, end = event.start.astimezone(EASTERN), _end(event)
    if end is None:
        return _clock(start)
    on = f"{end:%a, %b %d} " if end - start >= timedelta(days=1) else ""
    return f"{_clock(start)} - {on}{_clock(end)}"


def quick_add_url(event: Event) -> str:
    """A Google Calendar link that fills in a new event, in New York time."""
    start, end = event.start.astimezone(EASTERN), _end(event)
    if event.all_day:
        # Google's end date is exclusive: the day after the last one.
        last = end.date() if end else start.date()
        dates = f"{start:%Y%m%d}/{last + timedelta(days=1):%Y%m%d}"
    else:
        dates = f"{start:%Y%m%dT%H%M%S}/{end or start + DEFAULT_LENGTH:%Y%m%dT%H%M%S}"
    signup, source = web_url(event.signup_url, ""), web_url(event.source_url, "")
    details = [
        event.description,
        f"Sign up: {signup}" if signup else "",
        f"Source: {source}" if source else "",
    ]
    params = {
        "action": "TEMPLATE",
        "text": event.title,
        "dates": dates,
        "details": "\n\n".join(d for d in details if d),
        "location": event.location,
        "ctz": "America/New_York",
    }
    return f"https://www.google.com/calendar/render?{urlencode(params, quote_via=quote)}"


def _facts(event: Event) -> list[str]:
    """Date, time, location and price, leaving out what the page didn't give."""
    price = f"Price: {event.price}" if event.price else ""
    return [f for f in (_day_header(_day(event)), _times(event), event.location, price) if f]


def _event_text(event: Event) -> str:
    signup, source = web_url(event.signup_url, ""), web_url(event.source_url, "")
    lines = [event.title, event.source, *_facts(event)]
    lines.append(f"Sign up required: Yes ({signup})" if signup else "Sign up required: No")
    lines.append(event.description)
    lines.append(f"Add to calendar: {quick_add_url(event)}")
    lines.append(f"Source: {source}" if source else "")
    return "\n".join(line for line in lines if line)


def _link(url: str, label: str, style: str) -> str:
    return f'<a href="{html.escape(url)}" style="{style}">{html.escape(label)}</a>'


def _event_html(event: Event) -> str:
    esc = html.escape
    signup, source = web_url(event.signup_url, ""), web_url(event.source_url, "")
    facts = [*_facts(event), f"Sign up required: {'Yes' if signup else 'No'}"]
    buttons = ""
    if signup:
        buttons += _link(
            signup, "Sign Up", f"{BUTTON_STYLE}background-color:{CARD};color:{ACCENT};"
        )
    buttons += _link(
        quick_add_url(event),
        "Add to Calendar",
        f"{BUTTON_STYLE}background-color:{ACCENT};color:#ffffff;",
    )
    parts = [
        f'<div style="font-size:17px;font-weight:600;color:{TEXT};margin-bottom:2px;">'
        f"{esc(event.title)}</div>",
        f'<div style="font-size:13px;color:{MUTED};margin-bottom:12px;">{esc(event.source)}</div>',
        f'<div style="font-size:14px;color:{MUTED};line-height:1.5;margin-bottom:12px;">'
        f"{'<br>'.join(esc(f) for f in facts)}</div>",
    ]
    if event.description:
        parts.append(
            f'<div style="font-size:14px;color:{TEXT};line-height:1.5;margin-bottom:16px;">'
            f"{esc(event.description)}</div>"
        )
    parts.append(f"<div>{buttons}</div>")
    if source:
        parts.append(
            '<div style="font-size:13px;margin-top:12px;">'
            f"{_link(source, 'Source', f'color:{ACCENT};')}</div>"
        )
    return f'<div style="{CARD_STYLE}">\n' + "\n".join(parts) + "\n</div>"


def _empty_html(message: str) -> str:
    return f'<div style="{CARD_STYLE}color:{MUTED};font-size:14px;">{message}</div>'


def _unread_html(unread: list[tuple[str, SourceStatus]]) -> str:
    items = []
    for title, status in unread:
        url = web_url(status["url"], "")
        name = _link(url, title, f"color:{WARN_TEXT};") if url else html.escape(title)
        items.append(
            f'<li style="margin-bottom:4px;">{name} — {html.escape(status["reason"])}</li>'
        )
    return (
        f'<div style="background-color:{WARN_BG};border:1px solid {WARN_BORDER};'
        'border-radius:8px;padding:16px 16px 16px 20px;margin-bottom:16px;">\n'
        f'<div style="font-size:14px;font-weight:600;color:{WARN_TEXT};margin-bottom:8px;">'
        f"{UNREAD_HEADING}</div>\n"
        f'<ul style="margin:0;padding-left:16px;color:{WARN_TEXT};font-size:13px;">'
        + "".join(items)
        + "</ul>\n</div>"
    )


def _checked_html(checked: list[tuple[str, SourceStatus]]) -> str:
    lines = []
    for title, status in checked:
        url = web_url(status["url"], "")
        link = _link(url, url, f"color:{MUTED};") if url else ""
        mark = "OK" if status["read"] else "UNREAD"
        lines.append(f"{mark} — {html.escape(title)}: {link}")
    return (
        f'<div style="font-size:12px;color:{MUTED};padding-top:16px;'
        f'border-top:1px solid {BORDER};line-height:1.6;">\n'
        f'<div style="margin-bottom:6px;">Sources checked today ({len(checked)}):</div>\n'
        + "<br>\n".join(lines)
        + "\n</div>"
    )


def render_digest(
    events: list[Event], sources: Mapping[str, SourceStatus], run_date: date
) -> Digest:
    """``events`` are this run's, in the window; ``sources`` is keyed by source name."""
    ordered = sorted(events, key=lambda e: (e.start, e.source, e.title_key))
    today = [e for e in ordered if _day(e) == run_date]
    later = [e for e in ordered if _day(e) != run_date]
    days = [(day, list(group)) for day, group in itertools.groupby(later, key=_day)]
    checked = [(s.title, sources[s.name]) for s in SOURCES if s.name in sources]
    unread = [(title, status) for title, status in checked if not status["read"]]
    subject = f"{SUBJECT_TAG} {len(today)} today, {len(later)} this week"

    rule = "\n\n---\n\n"
    sections = [
        "TODAY'S EVENTS\n\n" + (rule.join(map(_event_text, today)) or NO_TODAY),
        "COMING UP THIS WEEK\n\n"
        + (
            rule.join(
                f"{_day_header(day)}\n\n{rule.join(map(_event_text, group))}" for day, group in days
            )
            or NO_LATER
        ),
    ]
    if unread:
        lines = [f"- {title}: {s['url']} ({s['reason']})" for title, s in unread]
        sections.append("\n".join([UNREAD_HEADING, *lines]))
    if checked:
        lines = [f"[{'OK' if s['read'] else 'UNREAD'}] {title}: {s['url']}" for title, s in checked]
        sections.append("\n".join([f"Sources checked today ({len(checked)}):", *lines]))

    today_html = "\n".join(map(_event_html, today)) or _empty_html(NO_TODAY)
    later_html = "\n".join(
        f'<div style="font-size:16px;font-weight:600;color:{MUTED};margin:16px 0 8px 0;'
        f'padding-top:8px;border-top:1px solid {BORDER};">{_day_header(day)}</div>\n'
        + "\n".join(map(_event_html, group))
        for day, group in days
    ) or _empty_html(NO_LATER)
    body = [
        today_html,
        f'<div style="font-size:20px;font-weight:700;color:{TEXT};margin:24px 0 12px 0;">'
        "Coming up this week</div>",
        later_html,
        _unread_html(unread) if unread else "",
        _checked_html(checked) if checked else "",
    ]
    table = 'role="presentation" cellpadding="0" cellspacing="0"'
    header = (
        f'<div style="font-size:20px;font-weight:700;color:{TEXT};">Today\'s Events</div>\n'
        f'<div style="font-size:14px;color:{MUTED};margin-top:4px;">{run_date.isoformat()} &mdash; '
        f"{len(today)} today &middot; {len(later)} this week</div>"
    )
    page = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{html.escape(subject)}</title>
</head>
<body style="margin:0;padding:0;background-color:{BG};font-family:{FONT};">
<table {table} width="100%" style="background-color:{BG};padding:24px 0;">
<tr><td align="center">
<table {table} width="600" style="max-width:600px;width:100%;background-color:{CARD};">
<tr><td style="padding:24px 24px 8px 24px;">
{header}
</td></tr>
<tr><td style="padding:16px 24px 24px 24px;">
{chr(10).join(part for part in body if part)}
</td></tr>
</table>
</td></tr>
</table>
</body>
</html>
"""
    return Digest(subject, "\n\n===\n\n".join(sections), page)
