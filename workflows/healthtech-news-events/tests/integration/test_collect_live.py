"""Integration test for Collect: one real listing page through the scraper and cleaning.

Checks the contract (the page loads, cleaning keeps linked headlines), not extraction quality,
and makes no LLM calls. Needs the local browser (`uv run crawl4ai-setup`, once).
Run: `uv run pytest -m integration workflows/healthtech-news-events`
"""

from __future__ import annotations

import pytest

from healthtech_news_events.collect.cleaning import clean_markdown
from healthtech_news_events.collect.nodes import MIN_CHARS
from healthtech_news_events.collect.sources import SOURCES
from healthtech_news_events.context import USER_AGENT
from workflow_lab.components.web_scraper import WebScraperInput, web_scraper

pytestmark = pytest.mark.integration


def test_a_listing_page_loads_and_cleans_to_headlines() -> None:
    _, url = SOURCES[0].pages[0]
    result = web_scraper(
        WebScraperInput(
            url=url,
            formats=["markdown"],
            min_chars=MIN_CHARS,
            user_agent=USER_AGENT,
            backends=["crawl4ai"],
        )
    )

    assert result.output.ok, result.output.failures
    text = clean_markdown(result.output.markdown or "")
    assert text.startswith("#"), text[:200]  # starts at the first linked headline
    assert text.count("](http") >= 5  # several article links survive cleaning
