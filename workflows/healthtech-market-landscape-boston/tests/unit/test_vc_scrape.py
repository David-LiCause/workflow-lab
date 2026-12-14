"""The scrape_vc node (one task per firm), through merge and export, with a fake scraper and LLM."""

import json
from datetime import date

import pytest
from pydantic import BaseModel

from healthtech_market_landscape_boston import context as context_module
from healthtech_market_landscape_boston.context import Context
from healthtech_market_landscape_boston.discovery import nodes as nodes_module
from healthtech_market_landscape_boston.discovery.graph import build_graph
from healthtech_market_landscape_boston.discovery.cleaning import split_long_lines
from healthtech_market_landscape_boston.discovery.sources import SOURCES
from healthtech_market_landscape_boston.discovery.vc_firms import VCFirm
from healthtech_market_landscape_boston.models import (
    COMPANIES_TABLE,
    REVIEW_QUEUE_TABLE,
    VC_TABLE,
    Company,
    ExtractedVC,
    ReviewItem,
)
from workflow_lab.components.web_scraper import PageAction, WebScraperOutput
from workflow_lab.metrics import Metrics, Result

DAY1, DAY2 = date(2026, 11, 25), date(2026, 12, 1)

HEALTH_FUND = VCFirm(
    firm_name="Health Fund", urls=["https://health.vc/portfolio"], focus="health_only"
)
BIG_FUND = VCFirm.model_validate(
    {
        "firm_name": "Big Fund",
        "urls": ["https://big.vc/p1", "https://big.vc/p2"],
        "focus": "multi_sector",
        "actions": [{"kind": "click_until_gone", "text": "Load more"}],
    }
)
FIRMS = [HEALTH_FUND, BIG_FUND]

PAGES = {  # url -> markdown the fake scraper returns; each page has a marker the LLM matches on
    "https://health.vc/portfolio": "PAGE health\n\n![Acme logo](https://cdn.test/acme.png) Acme",
    "https://big.vc/p1": "PAGE big-1",
    "https://big.vc/p2": "PAGE big-2",
}


def raw(data, confidence=0.9):
    return {
        "data_json": json.dumps(data),
        "extraction_confidence": confidence,
        "extraction_notes": "",
    }


REPLIES = {  # page marker -> the LLM's rows for that page
    "PAGE health": [
        raw({"name": "Acme Health", "website": "https://www.acme.org", "is_health": False}),
        # only links to the firm's own profile page: no website, keyed by name
        raw({"name": "Profile Only", "website": "https://health.vc/co/p", "is_health": True}),
    ],
    "PAGE big-1": [
        raw({"name": "Beta AI", "website": "https://beta.ai", "is_health": True}),
        raw({"name": "Fintech Co", "website": "https://fin.com", "is_health": False}),
    ],
    "PAGE big-2": [
        raw({"name": "Beta AI", "website": "beta.ai", "is_health": True}),  # also on page 1
        raw({"name": "Gamma Bio", "website": "https://gamma.bio", "is_health": True}),
        raw({"name": "No Flag Inc"}),  # missing is_health: rejected
    ],
}
INCUMBENT = {  # the incumbents report also lists Acme
    "name": "Acme Health",
    "website": "https://acme.org",
    "sector": "health_system",
    "also_academic": "no",
    "research_confidence": "high",
}


class FakeScraper:
    """Stands in for ``web_scraper``; records each input."""

    def __init__(self):
        self.pages = dict(PAGES)
        self.failing: set[str] = set()
        self.calls = []

    def __call__(self, input):
        self.calls.append(input)
        url = input.url
        if url in self.failing:
            output = WebScraperOutput(ok=False, url=url, failures=["crawl4ai: blocked"])
        else:
            output = WebScraperOutput(
                ok=True,
                url=url,
                final_url=url,
                status=200,
                backend="crawl4ai",
                markdown=self.pages[url],
            )
        return Result(output=output, metrics=Metrics())


class FakeLLM:
    model = "fake"

    def __init__(self):
        self.replies = dict(REPLIES)
        self.calls = []

    def complete_structured(self, messages, schema: type[BaseModel]):
        self.calls.append(messages)
        system, user = messages[0].content, messages[1].content
        if any(s.instructions in system for s in SOURCES):
            rows = [raw(INCUMBENT)] if "incumbents" in user else []
        else:
            rows = next(r for marker, r in self.replies.items() if marker in user)
        if isinstance(rows, Exception):
            raise rows
        return schema.model_validate({"rows": rows})


@pytest.fixture
def scraper(monkeypatch):
    fake = FakeScraper()
    monkeypatch.setattr(nodes_module, "web_scraper", fake)
    return fake


@pytest.fixture
def llm(monkeypatch):
    fake = FakeLLM()
    monkeypatch.setattr(context_module, "LLM", lambda model: fake)
    return fake


def make_context(tmp_path, run_date=DAY1):
    ctx = Context(
        storage_root=str(tmp_path / "storage"),
        database_url=f"sqlite:///{tmp_path}/companies.db",
        run_date=run_date,
    )
    for source in SOURCES:
        ctx.storage.write_text(f"research/reports/{source.name}_2026-11-25.md", f"# {source.name}")
    return ctx


@pytest.fixture
def graph():
    return build_graph(firms=FIRMS)


def companies(ctx):
    return {c.key: c for c in ctx.db.read(COMPANIES_TABLE, Company)}


def test_scrapes_each_page_with_the_firms_actions(tmp_path, graph, scraper, llm):
    state = graph.invoke({}, context=make_context(tmp_path))

    assert not state.get("errors")
    assert [r.url for r in scraper.calls if "big.vc" in r.url] == BIG_FUND.urls
    request = next(r for r in scraper.calls if r.url == "https://big.vc/p1")
    assert request.actions == [PageAction(kind="click_until_gone", text="Load more")]
    assert request.formats == ["markdown"]
    assert request.backends == ["crawl4ai"]  # no paid fallback unless use_unlocker
    assert state["vc_snapshots"]["vc_big_fund"] == [
        "snapshots/vc/big_fund-1_2026-11-25.md",
        "snapshots/vc/big_fund-2_2026-11-25.md",
    ]


def test_records_metrics_for_every_component_call(tmp_path, graph, scraper, llm):
    state = graph.invoke({}, context=make_context(tmp_path))

    pages = sum(len(firm.urls) for firm in FIRMS)
    # one extraction per report, and one fetch and one extraction per firm page
    assert len(state["metrics"]) == len(SOURCES) + 2 * pages


def test_snapshot_keeps_logo_alt_text_and_drops_image_urls(tmp_path, graph, scraper, llm):
    ctx = make_context(tmp_path)
    graph.invoke({}, context=ctx)

    text = ctx.storage.read_text("snapshots/vc/health_fund-1_2026-11-25.md")
    assert "Acme logo Acme" in text and "cdn.test" not in text


def test_health_filter_dedupe_and_extracted_vc_table(tmp_path, graph, scraper, llm):
    ctx = make_context(tmp_path)
    graph.invoke({}, context=ctx)

    rows = {(r.firm, r.key): r for r in ctx.db.read(VC_TABLE, ExtractedVC)}
    assert set(rows) == {
        ("Health Fund", "acme.org"),  # health-only firm: kept even though is_health is false
        ("Health Fund", "name:profile only"),
        ("Big Fund", "beta.ai"),  # once, though on both pages
        ("Big Fund", "gamma.bio"),  # Fintech Co dropped: multi-sector firm, not health
    }
    assert rows[("Health Fund", "name:profile only")].website == ""
    assert rows[("Big Fund", "beta.ai")].source_file == "snapshots/vc/big_fund-1_2026-11-25.md"

    [rejected] = ctx.db.read(REVIEW_QUEUE_TABLE, ReviewItem)
    assert (rejected.source_file, rejected.kind) == (
        "snapshots/vc/big_fund-2_2026-11-25.md",
        "validation_error",
    )


def test_merges_with_report_companies(tmp_path, graph, scraper, llm):
    ctx = make_context(tmp_path)
    graph.invoke({}, context=ctx)

    rows = companies(ctx)
    assert set(rows) == {"acme.org", "name:profile only", "beta.ai", "gamma.bio"}
    acme = rows["acme.org"]
    assert acme.sources == ["research_incumbents", "vc_health_fund"]
    assert acme.archetype == "healthcare_incumbent"  # the report wins
    beta = rows["beta.ai"]
    assert (beta.archetype, beta.sources, beta.status) == ("unclassified", ["vc_big_fund"], "new")


def test_rerun_same_day_makes_no_fetches_or_llm_calls(tmp_path, graph, scraper, llm):
    graph.invoke({}, context=make_context(tmp_path))
    fetches, llm_calls = len(scraper.calls), len(llm.calls)

    state = graph.invoke({}, context=make_context(tmp_path))

    assert (len(scraper.calls), len(llm.calls)) == (fetches, llm_calls)
    assert (state["inserted"], state["updated"]) == (0, 0)


def test_next_day_refetches_and_reuses_extraction_for_unchanged_pages(
    tmp_path, graph, scraper, llm
):
    graph.invoke({}, context=make_context(tmp_path))
    fetches, llm_calls = len(scraper.calls), len(llm.calls)

    later = make_context(tmp_path, run_date=DAY2)
    graph.invoke({}, context=later)

    assert len(scraper.calls) == fetches + 3  # every page fetched again
    assert len(llm.calls) == llm_calls  # same page text: extraction cache hit
    assert companies(later)["beta.ai"].status == "active"


def test_failed_page_is_an_error_and_firm_keeps_its_companies(tmp_path, graph, scraper, llm):
    graph.invoke({}, context=make_context(tmp_path))

    scraper.failing = {"https://big.vc/p2"}
    later = make_context(tmp_path, run_date=DAY2)
    state = graph.invoke({}, context=later)

    assert state["errors"] == ["vc_big_fund: https://big.vc/p2: crawl4ai: blocked"]
    assert "vc_big_fund" not in state["vc_extracted"]
    beta = companies(later)["beta.ai"]
    assert (beta.status, beta.last_seen) == ("new", DAY1)  # not marked missing
    assert companies(later)["acme.org"].last_seen == DAY2  # other sources still ran


def test_llm_failure_for_one_firm_does_not_stop_the_others(tmp_path, graph, scraper, llm):
    llm.replies = {**REPLIES, "PAGE big-2": ValueError("reply cut off")}
    ctx = make_context(tmp_path)

    state = graph.invoke({}, context=ctx)

    assert state["errors"] == ["vc_big_fund: ValueError: reply cut off"]
    assert set(state["vc_extracted"]) == {"vc_health_fund"}
    assert "acme.org" in companies(ctx)  # reports and the other firm still exported


def test_company_is_not_missing_while_one_of_its_sources_failed(tmp_path, graph, scraper, llm):
    # Day 1: Profile Only (no website) is listed by both firms, and Big Fund has its website,
    # so the two rows merge into one company keyed by domain.
    llm.replies = {
        **REPLIES,
        "PAGE big-2": [
            *REPLIES["PAGE big-2"],
            raw({"name": "Profile Only", "website": "https://profile.io", "is_health": True}),
        ],
    }
    graph.invoke({}, context=make_context(tmp_path))

    # Day 2: Big Fund fails, so Health Fund's name-only row can't merge into profile.io.
    scraper.failing = {"https://big.vc/p2"}
    later = make_context(tmp_path, run_date=DAY2)
    graph.invoke({}, context=later)

    rows = companies(later)
    assert rows["profile.io"].sources == ["vc_big_fund", "vc_health_fund"]
    assert rows["profile.io"].status == "new"  # not missing: one of its sources failed


def test_page_with_no_companies_is_an_error(tmp_path, graph, scraper, llm):
    llm.replies = {**REPLIES, "PAGE health": []}

    state = graph.invoke({}, context=make_context(tmp_path))

    assert state["errors"] == ["vc_health_fund: no companies found"]
    assert "vc_health_fund" not in state["vc_extracted"]


def test_split_long_lines_breaks_between_links_then_at_spaces():
    one_line = "[Acme](https://a.co) [Beta Health](https://b.co)[Gamma](https://g.co)"
    assert split_long_lines(one_line, 30).split("\n") == [
        "[Acme](https://a.co)",
        "[Beta Health](https://b.co)",
        "[Gamma](https://g.co)",
    ]
    assert split_long_lines("short\n" + "word " * 20, 30).split("\n")[0] == "short"
    assert all(len(line) <= 30 for line in split_long_lines("word " * 20, 30).split("\n"))


def test_company_dropped_by_a_firm_is_marked_missing(tmp_path, graph, scraper, llm):
    graph.invoke({}, context=make_context(tmp_path))

    llm.replies = {**REPLIES, "PAGE big-new": REPLIES["PAGE big-2"][:1]}  # Gamma Bio is gone
    scraper.pages["https://big.vc/p2"] = "PAGE big-new"
    later = make_context(tmp_path, run_date=DAY2)
    graph.invoke({}, context=later)

    assert companies(later)["gamma.bio"].status == "missing"
