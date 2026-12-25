"""Unit tests for digest: the real graph with a fake scraper and LLM, a tmp_path storage root and
a SQLite file. No network, keys or real LLM calls."""

from __future__ import annotations

import json
import threading
import time as clock
from datetime import UTC, date, datetime, time

import pytest
from pydantic import BaseModel

from components.metrics import Metrics, Result
from components.web_scraper import WebScraperOutput
from irl_events_digest import context as context_module
from irl_events_digest.context import EASTERN, Context, today_eastern
from irl_events_digest.digest import reading as reading_module
from irl_events_digest.digest import venture_lane
from irl_events_digest.digest.events import (
    clean_markdown,
    eastern,
    event_from_row,
    in_window,
    is_weekday_daytime,
    title_key,
)
from irl_events_digest.digest.graph import graph
from irl_events_digest.digest.sources import SOURCES, VENTURE_LANE_VENUE
from irl_events_digest.models import EVENTS_TABLE, REVIEW_QUEUE_TABLE, Event, EventRow, ReviewItem

TODAY = date(2026, 12, 24)  # a Thursday
BY_NAME = {s.name: s for s in SOURCES}


def row(title="Talk", day="2026-12-26", at="18:00", **fields) -> dict:
    return {"title": title, "start_date": day, "start_time": at, **fields}


def event(day="2026-12-26", at="18:00", **fields) -> Event:
    return event_from_row(
        EventRow.model_validate(row(day=day, at=at, **fields)),
        source="S",
        source_url="https://s.example/events",
        extraction_confidence=0.9,
    )


def api_item(title="Demo Night", utc="2026-12-28 23:00:00", **fields) -> dict:
    return {
        "title": title,
        "all_day": False,
        "start_date": "2026-12-28 18:00:00",
        "utc_start_date": utc,
        "utc_end_date": "2026-12-29 01:00:00",
        "url": "https://theventurelane.com/event/demo/",
        "cost": "",
        "description": "<p>Demos &amp; pizza</p>",
        "venue": [],
        **fields,
    }


def api_body(items, total_pages=1) -> str:
    return f"```\n{json.dumps({'events': items, 'total_pages': total_pages})}\n```"


class Web:
    """Stands in for ``web_scraper``. Every page holds its URL, so the fake LLM can tell which
    source it reads. URLs matching ``fail`` fail; the events API answers from ``api``."""

    def __init__(self):
        self.fail: set[str] = set()
        self.api = [api_body([api_item()])]
        self.inputs = []
        self.active = self.peak = 0
        self.lock = threading.Lock()

    def __call__(self, input):
        with self.lock:
            self.inputs.append(input)
            self.active += 1
            self.peak = max(self.peak, self.active)
        clock.sleep(0.02)
        with self.lock:
            self.active -= 1
        if input.url in self.fail or ("wp-json" in input.url and "wp-json" in self.fail):
            output = WebScraperOutput(ok=False, url=input.url, failures=["crawl4ai: HTTP 404"])
        elif "wp-json" in input.url:
            page = int(input.url.rsplit("page=", 1)[1])
            output = WebScraperOutput(ok=True, url=input.url, markdown=self.api[page - 1])
        else:
            output = WebScraperOutput(ok=True, url=input.url, markdown=f"PAGE <{input.url}>")
        return Result(output=output, metrics=Metrics(service_calls={"crawl4ai": 1}))


class LLM:
    """Returns ``rows[url]`` for the page it is shown; one default row otherwise."""

    model = "fake"

    def __init__(self):
        self.rows: dict[str, list[dict]] = {}
        self.calls = 0

    def complete_structured(self, messages, schema: type[BaseModel], *, usage=None):
        self.calls += 1
        url = messages[1].content.split("PAGE <")[1].split(">")[0]
        replies = [
            {
                "data_json": json.dumps(data),
                "extraction_confidence": data.pop("confidence", 0.9),
                "extraction_notes": "",
            }
            for data in [dict(r) for r in self.rows.get(url, [row()])]
        ]
        return schema.model_validate({"rows": replies})


@pytest.fixture
def web(monkeypatch: pytest.MonkeyPatch) -> Web:
    fake = Web()
    monkeypatch.setattr(reading_module, "web_scraper", fake)
    return fake


@pytest.fixture
def llm(monkeypatch: pytest.MonkeyPatch) -> LLM:
    fake = LLM()
    monkeypatch.setattr(context_module, "LLM", lambda *args, **kwargs: fake)
    return fake


@pytest.fixture
def context(tmp_path, web: Web, llm: LLM) -> Context:
    return Context(
        storage_root=str(tmp_path / "storage"),
        database_url=f"sqlite:///{tmp_path}/test.db",
        run_date=TODAY,
    )


def stored(context: Context) -> list[Event]:
    return context.database.read(EVENTS_TABLE, Event)


def test_sources_are_the_twelve_listed() -> None:
    assert len(SOURCES) == 12
    assert len({s.name for s in SOURCES}) == 12


@pytest.mark.parametrize(
    ("day", "kept"),
    [("2026-12-23", False), ("2026-12-24", True), ("2026-12-31", True), ("2027-01-01", False)],
)
def test_window_edges(day: str, kept: bool) -> None:
    assert in_window(event(day=day), TODAY) is kept


def test_today_is_the_new_york_date_when_utc_is_already_tomorrow(monkeypatch) -> None:
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 12, 25, 3, 0, tzinfo=UTC).astimezone(tz)

    monkeypatch.setattr(context_module, "datetime", Clock)

    assert today_eastern() == date(2026, 12, 24)


def test_window_uses_the_new_york_date_of_a_utc_start() -> None:
    late = event(day="2026-12-31", at="23:00")
    late.start = late.start.astimezone(UTC)  # 2027-01-01 in UTC, as read from the database

    assert in_window(late, TODAY)


@pytest.mark.parametrize(
    ("day", "at", "dropped"),
    [
        ("2026-12-28", "15:59", True),  # Monday
        ("2026-12-28", "16:00", False),
        ("2026-12-26", "09:00", False),  # Saturday
        ("2026-12-28", None, False),  # no time listed
    ],
)
def test_weekday_daytime(day: str, at: str | None, dropped: bool) -> None:
    assert is_weekday_daytime(event(day=day, at=at)) is dropped


def test_missing_details_stay_empty() -> None:
    found = event(at=None)

    assert (found.all_day, found.start.time(), found.end) == (True, time(0), None)
    assert (found.location, found.price, found.signup_url) == ("", "", "")


def test_links_are_absolute_and_web_only() -> None:
    assert event(signup_url="/e/1").signup_url == "https://s.example/e/1"
    assert event(signup_url="javascript:alert(1)").signup_url == ""


def test_an_end_past_midnight_is_the_next_day() -> None:
    assert event(at="21:00", end_time="01:00").end == eastern(date(2026, 12, 27), time(1))


def test_title_key_ignores_case_and_punctuation() -> None:
    assert title_key("AI & Society: Night!") == title_key("ai society  night")


def test_cleaning_drops_images_and_breaks_at_picture_links() -> None:
    page = "[![A \\(x\\)](https://i.example/a.png)](https://e.example/1)[One](u)[ ](v)[Two](w)"

    assert clean_markdown(page) == "[One](u)\n[Two](w)"


def test_venture_lane_parsing() -> None:
    items, total_pages = venture_lane.parse_response(api_body([api_item()], total_pages=3))
    found = venture_lane.to_event(items[0], "Venture Lane")

    assert total_pages == 3
    assert found.start == datetime(2026, 12, 28, 18, tzinfo=EASTERN)
    assert found.location == VENTURE_LANE_VENUE
    assert found.description == "Demos & pizza"
    assert found.signup_url == "https://theventurelane.com/event/demo/"


def test_venture_lane_reads_every_page_of_the_window(context: Context, web: Web) -> None:
    web.api = [
        api_body([api_item("One")], total_pages=2),
        api_body([api_item("Two")], total_pages=2),
    ]

    state = graph.invoke({}, context=context)

    urls = [i.url for i in web.inputs if "wp-json" in i.url]
    assert [u.rsplit("page=", 1)[1] for u in urls] == ["1", "2"]
    assert "start_date=2026-12-24&end_date=2026-12-31" in urls[0]
    assert [e.title for e in state["source_events"]["venture_lane"]] == ["One", "Two"]


def test_venture_lane_with_nothing_in_the_window_is_read(context: Context, web: Web) -> None:
    web.api = [api_body([], total_pages=0)]

    state = graph.invoke({}, context=context)

    assert state["sources"]["venture_lane"]["read"]


def test_venture_lane_falls_back_to_the_page(context: Context, web: Web, llm: LLM) -> None:
    web.fail = {"wp-json"}

    state = graph.invoke({}, context=context)

    assert state["sources"]["venture_lane"]["read"]
    assert [e.source_url for e in state["source_events"]["venture_lane"]] == [
        BY_NAME["venture_lane"].fallback_url
    ]


def test_seas_drops_weekday_daytime_events(context: Context, llm: LLM) -> None:
    llm.rows[BY_NAME["harvard_seas"].url] = [
        row("Early", "2026-12-28", "15:59"),
        row("Evening", "2026-12-28", "16:00"),
        row("Saturday", "2026-12-26", "09:00"),
    ]

    state = graph.invoke({}, context=context)

    titles = {e.title for e in state["source_events"]["harvard_seas"]}
    assert titles == {"Evening", "Saturday"}


def test_seas_uses_its_fallback_url(context: Context, web: Web) -> None:
    web.fail = {BY_NAME["harvard_seas"].url}

    state = graph.invoke({}, context=context)

    assert state["sources"]["harvard_seas"]["read"]
    assert any(i.url == BY_NAME["harvard_seas"].fallback_url for i in web.inputs)


def test_two_showings_on_one_day_are_two_rows_and_repeats_are_one(context, llm: LLM) -> None:
    llm.rows[BY_NAME["bso"].url] = [
        row("Concert", at="13:30"),
        row("Concert", at="20:00"),
        row("Concert!", at="20:00", price="$20"),
    ]

    graph.invoke({}, context=context)

    rows = [e for e in stored(context) if e.source == "Boston Symphony Orchestra"]
    assert [(e.start.astimezone(EASTERN).hour, e.price) for e in rows] == [(13, ""), (20, "$20")]


def test_a_page_with_no_events_is_unread(context: Context, llm: LLM) -> None:
    llm.rows[BY_NAME["bso"].url] = []

    state = graph.invoke({}, context=context)

    assert state["sources"]["bso"]["reason"] == "no events found on the page"


def test_a_page_with_only_later_events_is_read(context: Context, llm: LLM) -> None:
    llm.rows[BY_NAME["bso"].url] = [row(day="2027-03-01")]

    state = graph.invoke({}, context=context)

    assert state["sources"]["bso"]["read"]
    assert state["source_events"]["bso"] == []


def test_one_failing_source_is_unread_and_the_rest_are_saved(context, web: Web) -> None:
    web.fail = {BY_NAME["mit_museum"].url}

    state = graph.invoke({}, context=context)

    assert [n for n, s in state["sources"].items() if not s["read"]] == ["mit_museum"]
    assert "HTTP 404" in state["errors"][0]
    assert len({e.source for e in stored(context)}) == 11


def test_rows_that_fail_validation_or_confidence_go_to_review(context, llm: LLM) -> None:
    llm.rows[BY_NAME["bso"].url] = [row(), row(day="soon"), row("Unsure", confidence=0.2)]

    graph.invoke({}, context=context)

    review = context.database.read(REVIEW_QUEUE_TABLE, ReviewItem)
    assert sorted(r.kind for r in review) == ["low_confidence", "validation_error"]


def test_at_most_four_pages_are_fetched_at_once(context: Context, web: Web) -> None:
    graph.invoke({}, context=context)

    assert 1 < web.peak <= 4


def test_unlocker_is_never_used_for_sites_that_refuse(context: Context, web: Web) -> None:
    graph.invoke({}, context=context.model_copy(update={"use_unlocker": True}))

    backends = {i.url: i.backends for i in web.inputs}
    assert backends[BY_NAME["bso"].url] == ["crawl4ai", "brightdata"]
    assert backends[BY_NAME["mit_museum"].url] == ["crawl4ai"]
    assert backends[BY_NAME["harvard_book_store"].url] == ["crawl4ai"]


def test_rerun_reuses_saved_pages_and_adds_no_rows(context, web: Web, llm: LLM) -> None:
    first = graph.invoke({}, context=context)
    fetches, calls = len(web.inputs), llm.calls

    second = graph.invoke({}, context=context)

    assert (len(web.inputs), llm.calls) == (fetches, calls)
    assert (second["inserted"], second["updated"]) == (0, 0)
    assert len(stored(context)) == first["inserted"]


def test_first_seen_is_kept_on_a_later_day(context: Context) -> None:
    graph.invoke({}, context=context)
    graph.invoke({}, context=context.model_copy(update={"run_date": date(2026, 12, 25)}))

    assert {e.first_seen for e in stored(context) if e.source == "Boston AI Tinkerers"} == {TODAY}
