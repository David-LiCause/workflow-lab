"""Scrape one real portfolio page with its config. Needs Chromium (`uv run crawl4ai-setup`)."""

import re

import pytest

from healthtech_market_landscape_boston.context import Context
from healthtech_market_landscape_boston.discovery.vc_firms import load_vc_firms
from workflow_lab.components.web_scraper import FetchRequest

pytestmark = pytest.mark.integration


def test_bessemer_load_more_by_text_loads_the_full_list():
    [firm] = [f for f in load_vc_firms() if f.firm_name == "Bessemer Venture Partners"]
    [url] = firm.urls
    request = FetchRequest(
        url=url, formats=("markdown",), actions=firm.scraper_actions, timeout_s=240
    )

    result = Context().scraper.fetch_sync(url, request)

    companies = set(re.findall(r"bvp\.com/portfolio/([a-z0-9-]+)", result.markdown))
    assert len(companies) > 40  # 24 before clicking Load More (68 in December 2026)
