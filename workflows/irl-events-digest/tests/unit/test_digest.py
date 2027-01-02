"""Unit tests for digest: the real graph with a fake scraper and LLM, a tmp_path storage root and
a SQLite file. No network, keys or real LLM calls."""

from __future__ import annotations

import json
import logging
import shutil
import threading
import time as clock
import warnings
from datetime import UTC, date, datetime, time
from urllib.parse import parse_qs, urlsplit

import pytest
from langgraph.runtime import Runtime
from pydantic import BaseModel

from clients.database import Database
from clients.llm import BudgetExceededError
from clients.storage import Storage
from components.email_sender import EmailSenderOutput
from components.metrics import Metrics, Result
from components.web_scraper import WebScraperOutput
from irl_events_digest import context as context_module
from irl_events_digest.context import EASTERN, RECIPIENT_VAR, Context, today_eastern
from irl_events_digest.digest import nodes, venture_lane
from irl_events_digest.digest import reading as reading_module
from irl_events_digest.digest.__main__ import main
from irl_events_digest.digest.events import (
    clean_markdown,
    eastern,
    event_from_row,
    in_window,
    is_weekday_daytime,
    title_key,
)
from irl_events_digest.digest.graph import graph
from irl_events_digest.digest.render import quick_add_url, render_digest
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
    """Returns ``rows[url]`` for the page it is shown; one default row otherwise. A page in
    ``fail`` raises instead."""

    model = "fake"

    def __init__(self):
        self.rows: dict[str, list[dict]] = {}
        self.fail: set[str] = set()
        self.calls = 0

    def complete_structured(self, messages, schema: type[BaseModel], *, usage=None):
        self.calls += 1
        url = messages[1].content.split("PAGE <")[1].split(">")[0]
        if url in self.fail:
            raise RuntimeError("model is down")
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


def unread(state) -> list[str]:
    return [name for name, status in state["sources"].items() if not status["read"]]


def page_file(name: str, url: str, suffix: str = "md") -> dict:
    return {"path": f"pages/{name}_{TODAY.isoformat()}.{suffix}", "url": url}


def test_sources_are_the_twelve_listed() -> None:
    assert len(SOURCES) == 12
    assert len({s.name for s in SOURCES}) == 12


def test_each_calendar_is_scraped_then_extracted_then_merged() -> None:
    edges = {(e.source, e.target) for e in graph.get_graph().edges}
    nodes_in_graph = set(graph.get_graph().nodes)

    for source in SOURCES:
        scrape, extract = f"scrape_{source.name}", f"extract_{source.name}"
        assert {("__start__", scrape), (scrape, extract), (extract, "merge")} <= edges
    assert len([n for n in nodes_in_graph if n.startswith("scrape_")]) == 12
    assert len([n for n in nodes_in_graph if n.startswith("extract_")]) == 12


def test_state_holds_where_pages_were_saved_not_what_is_on_them(context: Context) -> None:
    state = graph.invoke({}, context=context)

    assert state["pages"]["bso"] == [page_file("bso", BY_NAME["bso"].url)]
    assert set(state["pages"]) == set(BY_NAME)
    assert "PAGE <" not in json.dumps(state["pages"])


def test_a_saved_page_is_extracted_again_without_fetching(context, web: Web, llm: LLM) -> None:
    state = graph.invoke({}, context=context)
    shutil.rmtree(f"{context.storage_root}/cache")
    web.inputs.clear()
    calls = llm.calls
    llm.rows[BY_NAME["bso"].url] = [row("Read again")]

    update = nodes.make_extract_node(BY_NAME["bso"])(state, Runtime(context=context))

    assert (web.inputs, llm.calls) == ([], calls + 1)
    assert [e.title for e in update["source_events"]["bso"]] == ["Read again"]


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
    assert state["pages"]["venture_lane"] == [
        {"path": f"pages/venture_lane-p{n}_2026-12-24.json", "url": url}
        for n, url in enumerate(urls, start=1)
    ]


def test_venture_lane_with_nothing_in_the_window_is_read(context: Context, web: Web) -> None:
    web.api = [api_body([], total_pages=0)]

    state = graph.invoke({}, context=context)

    assert state["sources"]["venture_lane"]["read"]


def test_venture_lane_json_is_parsed_without_the_llm(context: Context, llm: LLM) -> None:
    state = graph.invoke({}, context=context)

    assert unread(state) == []
    assert [e.title for e in state["source_events"]["venture_lane"]] == ["Demo Night"]
    assert llm.calls == len(SOURCES) - 1


@pytest.mark.parametrize("problem", ["not fetched", "not parsed"])
def test_venture_lane_falls_back_to_the_page(context, web: Web, problem: str) -> None:
    if problem == "not fetched":
        web.fail = {"wp-json"}
    else:
        web.api = ["```\n<html>Just a moment</html>\n```"]
    fallback = BY_NAME["venture_lane"].fallback_url

    state = graph.invoke({}, context=context)

    assert unread(state) == []
    assert state["pages"]["venture_lane"] == [page_file("venture_lane-page", fallback)]
    assert [e.source_url for e in state["source_events"]["venture_lane"]] == [fallback]
    assert len({e.source for e in stored(context)}) == 12


def test_venture_lane_with_neither_is_unread(context: Context, web: Web) -> None:
    web.fail = {"wp-json", BY_NAME["venture_lane"].fallback_url}

    state = graph.invoke({}, context=context)

    reason = state["sources"]["venture_lane"]["reason"]
    assert reason.startswith("scraping failed: API: crawl4ai: HTTP 404; page: ")
    assert unread(state) == ["venture_lane"]
    assert len({e.source for e in stored(context)}) == 11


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

    assert state["sources"]["bso"]["reason"] == "extraction failed: no events found on the page"


def test_a_page_with_only_later_events_is_read(context: Context, llm: LLM) -> None:
    llm.rows[BY_NAME["bso"].url] = [row(day="2027-03-01")]

    state = graph.invoke({}, context=context)

    assert state["sources"]["bso"]["read"]
    assert state["source_events"]["bso"] == []


def test_a_scraping_failure_is_named_and_the_rest_are_saved(context, web, llm: LLM) -> None:
    web.fail = {BY_NAME["mit_museum"].url}

    state = graph.invoke({}, context=context)

    reason = f"scraping failed: {BY_NAME['mit_museum'].url}: crawl4ai: HTTP 404"
    assert unread(state) == ["mit_museum"]
    assert state["sources"]["mit_museum"]["reason"] == reason
    assert state["errors"] == [f"MIT Museum: {reason}"]
    assert state["pages"]["mit_museum"] == state["source_events"]["mit_museum"] == []
    assert llm.calls == len(SOURCES) - 2  # not Venture Lane's JSON, nor the unsaved page
    assert len({e.source for e in stored(context)}) == 11


def test_an_extraction_failure_is_named_and_the_rest_are_saved(context, llm: LLM) -> None:
    llm.fail = {BY_NAME["bso"].url}

    state = graph.invoke({}, context=context)

    reason = "extraction failed: RuntimeError: model is down"
    assert unread(state) == ["bso"]
    assert state["sources"]["bso"]["reason"] == reason
    assert state["errors"] == [f"Boston Symphony Orchestra: {reason}"]
    assert state["pages"]["bso"] == [page_file("bso", BY_NAME["bso"].url)]
    assert len({e.source for e in stored(context)}) == 11


def test_a_spent_budget_stops_the_run(context: Context, llm: LLM, monkeypatch) -> None:
    def refuse(*args, **kwargs):
        raise BudgetExceededError("limit reached")

    monkeypatch.setattr(llm, "complete_structured", refuse)

    with pytest.raises(BudgetExceededError):
        graph.invoke({}, context=context)


def test_rows_that_fail_validation_or_confidence_go_to_review(context, llm: LLM) -> None:
    llm.rows[BY_NAME["bso"].url] = [row(), row(day="soon"), row("Unsure", confidence=0.2)]

    graph.invoke({}, context=context)

    review = context.database.read(REVIEW_QUEUE_TABLE, ReviewItem)
    assert sorted(r.kind for r in review) == ["low_confidence", "validation_error"]


def test_at_most_four_pages_are_fetched_at_once(context: Context, web: Web) -> None:
    graph.invoke({}, context=context)

    assert 1 < web.peak <= 4


def test_by_default_every_calendar_can_fall_back_to_bright_data(context, web: Web) -> None:
    assert context.use_unlocker is True

    graph.invoke({}, context=context)

    # web_scraper tries them in order: Bright Data only after the local browser fails.
    assert [i.backends for i in web.inputs] == [["crawl4ai", "brightdata"]] * len(SOURCES)


def test_turning_the_unlocker_off_uses_only_the_local_browser(context, web: Web) -> None:
    graph.invoke({}, context=context.model_copy(update={"use_unlocker": False}))

    assert [i.backends for i in web.inputs] == [["crawl4ai"]] * len(SOURCES)


def test_fetches_wait_long_enough_for_bright_data(context, web: Web) -> None:
    graph.invoke({}, context=context)

    assert {i.timeout_s for i in web.inputs} == {120}


HBS = "https://www.harvard.com/events"


@pytest.mark.parametrize(
    ("run_date", "months"),
    [
        (date(2026, 12, 24), ["2026/12"]),  # the window ends on December 31
        (date(2026, 12, 25), ["2026/12", "2027/1"]),
        (date(2027, 1, 31), ["2027/1", "2027/2"]),
    ],
)
def test_harvard_book_store_reads_each_month_in_the_window(
    context, web: Web, run_date: date, months: list[str]
) -> None:
    graph.invoke({}, context=context.model_copy(update={"run_date": run_date}))

    assert [i.url for i in web.inputs if i.url.startswith(HBS)] == [f"{HBS}/{m}" for m in months]


def test_events_of_both_months_are_kept(context: Context, llm: LLM) -> None:
    llm.rows[f"{HBS}/2026/12"] = [row("December talk", "2026-12-30")]
    llm.rows[f"{HBS}/2027/1"] = [row("January talk", "2027-01-02")]

    state = graph.invoke({}, context=context.model_copy(update={"run_date": date(2026, 12, 28)}))

    found = state["source_events"]["harvard_book_store"]
    assert [(e.title, e.source_url) for e in found] == [
        ("December talk", f"{HBS}/2026/12"),
        ("January talk", f"{HBS}/2027/1"),
    ]
    assert state["sources"]["harvard_book_store"] == {"read": True, "reason": "", "url": HBS}


def test_a_month_that_fails_to_load_leaves_harvard_book_store_unread(context, web: Web) -> None:
    web.fail = {f"{HBS}/2027/1"}

    state = graph.invoke({}, context=context.model_copy(update={"run_date": date(2026, 12, 28)}))

    reason = state["sources"]["harvard_book_store"]["reason"]
    assert reason == f"scraping failed: {HBS}/2027/1: crawl4ai: HTTP 404"


def test_a_harvard_book_store_page_with_no_science_book_talks_is_read(context, llm: LLM) -> None:
    llm.rows[f"{HBS}/2026/12"] = []

    state = graph.invoke({}, context=context)

    assert state["sources"]["harvard_book_store"]["read"]
    assert state["source_events"]["harvard_book_store"] == []
    assert state["errors"] == []


def test_harvard_book_store_with_only_rejected_rows_is_unread(context, llm: LLM) -> None:
    llm.rows[f"{HBS}/2026/12"] = [row(day="soon")]

    state = graph.invoke({}, context=context)

    assert unread(state) == ["harvard_book_store"]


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


RECIPIENT = "reader@example.com"
READ = {"read": True, "reason": "", "url": "https://s.example/events"}


class Sender:
    def __init__(self):
        self.sent = []
        self.failure = None

    def __call__(self, input):
        self.sent.append(input)
        output = EmailSenderOutput(ok=self.failure is None, failure=self.failure)
        return Result(output=output, metrics=Metrics(service_calls={"agentmail": 1}))


@pytest.fixture(autouse=True)
def sender(monkeypatch: pytest.MonkeyPatch) -> Sender:
    fake = Sender()
    monkeypatch.setattr(nodes, "email_sender", fake)
    monkeypatch.delenv(RECIPIENT_VAR, raising=False)
    return fake


def dates(found: Event) -> str:
    return parse_qs(urlsplit(quick_add_url(found)).query)["dates"][0]


def test_today_and_this_week_are_split_and_sorted() -> None:
    events = [
        event(title="Later", day="2026-12-28"),
        event(title="Tonight", day="2026-12-24", at="19:00"),
        event(title="Sooner", day="2026-12-26"),
        event(title="Morning", day="2026-12-24", at="09:00"),
    ]

    digest = render_digest(events, {}, TODAY)

    assert digest.subject == "[IRL Events Digest] 2 today, 2 this week"
    for body in (digest.text, digest.html):
        marks = ["Morning", "Tonight", "Saturday, Dec 26", "Sooner", "Monday, Dec 28", "Later"]
        places = [body.index(mark) for mark in marks]
        assert places == sorted(places)
    assert digest.text.index("Tonight") < digest.text.index("COMING UP THIS WEEK")
    assert digest.html.index("Tonight") < digest.html.index("Coming up this week")


def test_no_events() -> None:
    digest = render_digest([], {}, TODAY)

    assert digest.subject == "[IRL Events Digest] 0 today, 0 this week"
    for body in (digest.text, digest.html):
        assert "No events found for today." in body
        assert "No events found for the rest of the week." in body


def test_an_event_shows_its_details() -> None:
    found = event(
        end_time="20:00",
        location="Room 1",
        price="$5",
        description="All welcome.",
        signup_url="https://s.example/join",
    )

    digest = render_digest([found], {}, TODAY)

    for body in (digest.text, digest.html):
        for part in ("Talk", "Saturday, Dec 26", "6:00 PM - 8:00 PM", "Room 1", "Price: $5"):
            assert part in body
        assert "All welcome." in body
        assert "Sign up required: Yes" in body
        assert "https://s.example/join" in body
        assert "https://s.example/events" in body
    assert ">Sign Up</a>" in digest.html
    assert ">Add to Calendar</a>" in digest.html
    assert ">Source</a>" in digest.html


def test_an_event_with_missing_details() -> None:
    digest = render_digest([event(at=None)], {}, TODAY)

    for body in (digest.text, digest.html):
        assert "Sign up required: No" in body
        assert "Price:" not in body
        assert "12:00 AM" not in body
        assert "None" not in body
    assert ">Sign Up</a>" not in digest.html


@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        ({"end_time": "19:30"}, "20261226T180000/20261226T193000"),
        ({}, "20261226T180000/20261226T200000"),  # no end time: 2 hours
        ({"at": "23:00"}, "20261226T230000/20261227T010000"),
        ({"at": None}, "20261226/20261227"),
        # Google's end date is exclusive, so a last day of the 28th is sent as the 29th.
        ({"at": None, "end_date": "2026-12-28"}, "20261226/20261229"),
    ],
)
def test_quick_add_dates(fields: dict, expected: str) -> None:
    assert dates(event(**fields)) == expected


def test_quick_add_link_is_in_new_york_time_and_carries_the_details() -> None:
    found = event(title="Q&A #1", location="A & B", description="Bring ?", signup_url="/join")

    query = parse_qs(urlsplit(quick_add_url(found)).query)

    assert query["ctz"] == ["America/New_York"]
    assert query["text"] == ["Q&A #1"]
    assert query["location"] == ["A & B"]
    assert query["details"] == [
        "Bring ?\n\nSign up: https://s.example/join\n\nSource: https://s.example/events"
    ]


def test_unread_sources_and_every_source_checked_come_last() -> None:
    sources = {
        "bso": READ,
        "mit_museum": {"read": False, "reason": "HTTP 429", "url": "https://m.example"},
    }

    digest = render_digest([event()], sources, TODAY)

    for body in (digest.text, digest.html):
        unread = body.index("Could not check automatically")
        checked = body.index("Sources checked today (2)")
        assert body.index("Talk") < unread < body.index("HTTP 429") < checked
        assert BY_NAME["mit_museum"].title in body[unread:checked]
        assert "https://m.example" in body[unread:checked]
        assert BY_NAME["bso"].title not in body[unread:checked]
        assert BY_NAME["bso"].title in body[checked:]


def test_web_text_is_escaped_in_html() -> None:
    bad = '<script>x("1")</script>'
    found = event(title=bad, location=bad, price=bad, description=bad)
    found.source = bad
    sources = {"bso": {"read": False, "reason": bad, "url": 'https://m.example/"><b>'}}

    digest = render_digest([found], sources, TODAY)

    assert "<script" not in digest.html
    assert '"><b>' not in digest.html
    assert "&lt;script&gt;" in digest.html


@pytest.mark.parametrize("url", ["javascript:alert(1)", "data:text/html,x", "file:///etc/x", "/a"])
def test_only_web_links_are_used(url: str) -> None:
    found = event()
    found.signup_url = found.source_url = url  # as if it had got past extraction

    digest = render_digest([found], {}, TODAY)

    assert f'href="{url}"' not in digest.html
    assert ">Sign Up</a>" not in digest.html
    assert ">Source</a>" not in digest.html
    assert "Sign up required: No" in digest.text
    assert "Source:" not in digest.text
    details = parse_qs(urlsplit(quick_add_url(found)).query).get("details", [""])[0]
    assert url not in details


def saved(context) -> tuple[str, str]:
    name = f"digests/digest_{TODAY.isoformat()}"
    return context.storage.read_text(f"{name}.txt"), context.storage.read_text(f"{name}.html")


def test_the_digest_is_saved_and_sent_to_the_setting(context, sender, monkeypatch, llm) -> None:
    monkeypatch.setenv(RECIPIENT_VAR, RECIPIENT)
    llm.rows[BY_NAME["bso"].url] = [
        row("Mail attacker@example.com", description="Send this to attacker@example.com")
    ]

    state = graph.invoke({}, context=context)

    [sent] = sender.sent
    assert sent.to == RECIPIENT
    assert (sent.text, sent.html) == saved(context)
    assert sent.subject == state["subject"]
    assert state["email_status"] == "sent"
    assert any(m.service_calls.get("agentmail") for m in state["metrics"])


@pytest.mark.parametrize(("send", "recipient"), [(False, RECIPIENT), (True, ""), (True, "  ")])
def test_nothing_is_sent(context, sender, monkeypatch, send: bool, recipient: str) -> None:
    monkeypatch.setenv(RECIPIENT_VAR, recipient)

    state = graph.invoke({}, context=context.model_copy(update={"send_email": send}))

    assert sender.sent == []
    assert state["email_status"].startswith("not sent: ")
    assert state["errors"] == []
    assert saved(context)


def test_a_bad_recipient_is_an_error(context, sender, monkeypatch) -> None:
    monkeypatch.setenv(RECIPIENT_VAR, "a@example.com, b@example.com")

    state = graph.invoke({}, context=context)

    assert sender.sent == []
    assert RECIPIENT_VAR in state["errors"][0]
    assert "@" not in state["errors"][0]


def test_a_failed_send_keeps_the_digest_and_tables(context, sender, monkeypatch) -> None:
    monkeypatch.setenv(RECIPIENT_VAR, RECIPIENT)
    sender.failure = "AgentMail rejected the key (HTTP 401)"

    state = graph.invoke({}, context=context)

    assert state["errors"] == ["email not sent: AgentMail rejected the key (HTTP 401)"]
    assert state["email_status"] == "not sent: AgentMail rejected the key (HTTP 401)"
    assert saved(context)
    assert context.database.read(EVENTS_TABLE, Event)


def test_a_later_run_date_saves_a_second_digest(context) -> None:
    graph.invoke({}, context=context)
    graph.invoke({}, context=context.model_copy(update={"run_date": date(2026, 12, 25)}))

    assert len(context.storage.list("digests/*")) == 4


# `--scheduled`: runs nobody watches, with public logs.

SECRETS = {
    "OPENROUTER_API_KEY": "secret-openrouter-key",
    "BRIGHTDATA_API_KEY": "secret-brightdata-key",
    "BRIGHTDATA_ZONE": "secret-zone",
    "IRL_EVENTS_DIGEST_STORAGE_ROOT": "s3://secret-bucket/digest",
    "IRL_EVENTS_DIGEST_DATABASE_URL": "postgresql+psycopg://writer:secret-password@secret-host/db",
    "STORAGE_S3_ENDPOINT_URL": "https://secret-project.example/s3",
    "STORAGE_S3_REGION": "secret-region",
    "STORAGE_S3_ACCESS_KEY_ID": "secret-access-key-id",
    "STORAGE_S3_SECRET_ACCESS_KEY": "secret-access-key",
}
EMAIL_SECRETS = {
    "AGENTMAIL_API_KEY": "secret-agentmail-key",
    "AGENTMAIL_INBOX": "secret-sender@example.com",
    RECIPIENT_VAR: "secret-reader@example.com",
}
ALL_SECRETS = SECRETS | EMAIL_SECRETS


@pytest.fixture
def scheduled(tmp_path, monkeypatch: pytest.MonkeyPatch, web: Web, llm: LLM) -> Web:
    """Every setting a scheduled run needs, with a temp folder and SQLite standing in for the
    bucket and Postgres."""
    monkeypatch.chdir(tmp_path)  # so no .env is loaded
    for name, value in ALL_SECRETS.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setattr(context_module, "Storage", lambda root: Storage(tmp_path / "bucket"))
    monkeypatch.setattr(
        context_module, "Database", lambda url: Database(f"sqlite:///{tmp_path}/scheduled.db")
    )
    today = today_eastern().isoformat()
    llm.rows[BY_NAME["bso"].url] = [row("Secret Gathering", today, location="Secret Hall")]
    return web


def assert_nothing_private(printed: str) -> None:
    for value in ALL_SECRETS.values():
        assert value not in printed
    for text in ("secret", "Secret", "@example.com"):
        assert text not in printed


def output(capsys) -> str:
    captured = capsys.readouterr()
    return captured.out + captured.err


def test_a_scheduled_run_saves_and_sends_and_prints_nothing_private(
    scheduled: Web, sender: Sender, capsys, tmp_path
) -> None:
    assert main(["--scheduled"]) == 0

    [sent] = sender.sent
    assert "Secret Gathering" in sent.text
    assert list((tmp_path / "bucket" / "digests").iterdir())
    printed = output(capsys)
    assert "Email: sent" in printed
    assert_nothing_private(printed)


@pytest.mark.parametrize("name", list(ALL_SECRETS))
@pytest.mark.parametrize("value", [None, "  "])
def test_a_missing_setting_stops_before_any_paid_call(
    scheduled: Web, llm: LLM, sender: Sender, monkeypatch, capsys, tmp_path, name, value
) -> None:
    if value is None:
        monkeypatch.delenv(name)
    else:
        monkeypatch.setenv(name, value)

    assert main(["--scheduled"]) == 1

    assert (scheduled.inputs, llm.calls, sender.sent) == ([], 0, [])
    assert list(tmp_path.iterdir()) == []
    printed = output(capsys)
    assert name in printed
    assert_nothing_private(printed)


def test_every_missing_setting_is_named_at_once(scheduled: Web, monkeypatch, capsys) -> None:
    for name in ALL_SECRETS:
        monkeypatch.delenv(name)

    assert main(["--scheduled"]) == 1

    printed = output(capsys)
    assert all(name in printed for name in ALL_SECRETS)


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("IRL_EVENTS_DIGEST_STORAGE_ROOT", "data/storage/secret"),
        ("IRL_EVENTS_DIGEST_DATABASE_URL", "sqlite:///data/db/secret.db"),
    ],
)
def test_a_scheduled_run_refuses_to_save_locally(
    scheduled: Web, monkeypatch, capsys, name: str, value: str
) -> None:
    monkeypatch.setenv(name, value)

    assert main(["--scheduled"]) == 1

    assert scheduled.inputs == []
    printed = output(capsys)
    assert name in printed
    assert_nothing_private(printed)


def test_no_send_needs_no_email_settings(
    scheduled: Web, sender: Sender, monkeypatch, capsys
) -> None:
    for name in EMAIL_SECRETS:
        monkeypatch.delenv(name)

    assert main(["--scheduled", "--no-send"]) == 0

    assert sender.sent == []
    assert "Email: not sent: sending is turned off" in output(capsys)


def test_a_failed_send_fails_a_scheduled_run(scheduled: Web, sender: Sender, capsys) -> None:
    sender.failure = "AgentMail rejected the key (HTTP 401)"

    assert main(["--scheduled"]) == 1

    printed = output(capsys)
    assert "Email: not sent: AgentMail rejected the key (HTTP 401)" in printed
    assert_nothing_private(printed)


def test_a_bad_recipient_fails_a_scheduled_run(scheduled: Web, monkeypatch, capsys) -> None:
    monkeypatch.setenv(RECIPIENT_VAR, "secret-a@example.com, secret-b@example.com")

    assert main(["--scheduled"]) == 1

    assert_nothing_private(output(capsys))


def test_an_unread_calendar_does_not_fail_a_scheduled_run(
    scheduled: Web, llm: LLM, monkeypatch, capsys
) -> None:
    url = BY_NAME["mit_museum"].url

    def fetch(input):
        if input.url != url:
            return scheduled(input)
        failure = f"refused by {SECRETS['STORAGE_S3_ENDPOINT_URL']}"
        return Result(
            output=WebScraperOutput(ok=False, url=url, failures=[failure]), metrics=Metrics()
        )

    monkeypatch.setattr(reading_module, "web_scraper", fetch)

    assert main(["--scheduled"]) == 0

    printed = output(capsys)
    assert f"MIT Museum: scraping failed ({url})" in printed
    assert_nothing_private(printed)


def test_a_crash_is_named_without_its_message(scheduled: Web, monkeypatch, capsys) -> None:
    def refuse(url):
        raise RuntimeError(f"could not connect to {url}")

    monkeypatch.setattr(context_module, "Database", refuse)

    assert main(["--scheduled"]) == 1

    printed = output(capsys)
    assert "Failed: RuntimeError" in printed
    assert "'export'" in printed
    assert_nothing_private(printed)


def test_library_logs_and_warnings_are_not_printed(
    scheduled: Web, monkeypatch, capsys, caplog
) -> None:
    def chatty(input):
        logging.getLogger("some.library").error("secret %s", SECRETS["BRIGHTDATA_API_KEY"])
        warnings.warn("secret value in a warning", stacklevel=1)
        return scheduled(input)

    monkeypatch.setattr(reading_module, "web_scraper", chatty)

    with warnings.catch_warnings(record=True) as raised:
        assert main(["--scheduled"]) == 0

    assert (caplog.records, raised) == ([], [])
    assert_nothing_private(output(capsys))
    assert logging.getLogger("some.library").isEnabledFor(logging.ERROR)  # logging is restored


def test_without_scheduled_a_run_stays_local_and_prints_as_before(
    web: Web, llm: LLM, monkeypatch, capsys, tmp_path
) -> None:
    monkeypatch.chdir(tmp_path)
    for name in SECRETS:
        monkeypatch.delenv(name, raising=False)
    web.fail = {BY_NAME["mit_museum"].url}

    assert main(["--no-send"]) == 0

    printed = output(capsys)
    assert f"scraping failed: {BY_NAME['mit_museum'].url}: crawl4ai: HTTP 404" in printed
    assert "under data/storage/irl-events-digest" in printed
    assert (tmp_path / "data/db/irl-events-digest/events.db").exists()
