"""Unit tests for the evals' scoring and calendars. No model, network or pydantic-evals."""

from __future__ import annotations

import runpy
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from irl_events_digest.digest.events import WINDOW_DAYS, clean_markdown, title_key
from irl_events_digest.digest.reading import listing_pages
from irl_events_digest.digest.sources import SOURCES

EVALS = Path(__file__).parents[2] / "evals"
scoring = SimpleNamespace(**runpy.run_path(str(EVALS / "scoring.py")))
CALENDARS = runpy.run_path(str(EVALS / "calendars.py"))["CALENDARS"]

UNREAD = {"harvard_fas"}  # its events page is gone

EXPECTED = [("jazz night", "2027-01-05 19:00"), ("jazz night", "2027-01-06 19:00")]
HIKE = ("blue hills hike", "2027-01-07")


def scores(saved, expected) -> tuple:
    """(found, no extra, date and time, no duplicates)"""
    return (
        scoring.events_found(saved, expected),
        scoring.no_extra_events(saved, expected),
        scoring.date_and_time_correct(saved, expected),
        scoring.no_duplicates(saved),
    )


@pytest.mark.parametrize(
    ("saved", "expected", "result"),
    [
        pytest.param([*EXPECTED[::-1], HIKE], [*EXPECTED, HIKE], (1, 1, 1, True), id="perfect"),
        pytest.param(EXPECTED[:1], EXPECTED, (0.5, 1, 1, True), id="missed a showing"),
        pytest.param(
            [*EXPECTED, ("book sale", "2027-01-05")], EXPECTED, (1, 2 / 3, 1, True), id="extra"
        ),
        pytest.param(
            [EXPECTED[0], ("jazz night", "2027-01-06 07:00")],
            EXPECTED,
            (1, 1, 0.5, True),
            id="wrong time",
        ),
        pytest.param([("blue hills hike", "2027-01-08")], [HIKE], (1, 1, 0, True), id="wrong day"),
        pytest.param(
            [("blue hills hike", "2027-01-07 00:00")], [HIKE], (1, 1, 0, True), id="made-up time"
        ),
        # The copy isn't extra, and doesn't stand in for the showing that was missed.
        pytest.param(
            [EXPECTED[0], ("jazz night", "2027-01-05")],
            EXPECTED,
            (0.5, 1, 1, False),
            id="duplicate",
        ),
        pytest.param(
            [("winter series jazz night", "2027-01-05 19:00")],
            EXPECTED[:1],
            (1, 1, 1, True),
            id="longer title",
        ),
        pytest.param([("jazz", "2027-01-05")], EXPECTED[:1], (0, 0, None, True), id="one word"),
        pytest.param([], EXPECTED, (0, None, None, True), id="nothing saved"),
        pytest.param([], [], (None, 1, None, True), id="empty week"),
        pytest.param([HIKE], [], (None, 0, None, True), id="extra in an empty week"),
    ],
)
def test_scores(saved, expected, result) -> None:
    assert scores(saved, expected) == pytest.approx(result)


def test_one_calendar_per_source_that_needs_the_llm() -> None:
    needs_llm = {s.name for s in SOURCES if s.kind == "page"} - UNREAD
    assert len(CALENDARS) == 10
    assert {c.source for c in CALENDARS} == needs_llm
    by_name = {s.name: s for s in SOURCES}
    for calendar in CALENDARS:
        source = by_name[calendar.source]
        urls = [url for _, url in listing_pages(source, calendar.run_date)]
        assert calendar.url in (*urls, source.fallback_url)


@pytest.mark.parametrize("calendar", CALENDARS, ids=lambda c: c.source)
def test_calendar_is_consistent(calendar) -> None:
    rows = [(title_key(title), start) for title, start in calendar.events]
    assert rows
    assert scores(rows, rows) == (1, 1, 1, True)
    last = calendar.run_date + timedelta(days=WINDOW_DAYS)
    page = title_key(calendar.page)
    for title, start in rows:
        assert calendar.run_date <= date.fromisoformat(start[:10]) <= last
        assert title in page
    assert calendar.page.strip() == clean_markdown(calendar.page)  # as the workflow saves it
    assert "@" not in calendar.page.replace(" @ ", "")  # no email addresses
