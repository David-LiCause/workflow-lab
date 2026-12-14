"""Scrape one real portfolio page with its config. Needs Chromium (`uv run crawl4ai-setup`)."""

import re

import pytest

from healthtech_market_landscape_boston.context import Context
from healthtech_market_landscape_boston.discovery.nodes import VC_MIN_CHARS
from healthtech_market_landscape_boston.discovery.vc_firms import load_vc_firms
from workflow_lab.components.web_scraper import WebScraperInput, web_scraper

pytestmark = pytest.mark.integration


def test_bessemer_load_more_by_text_loads_the_full_list():
    [firm] = [f for f in load_vc_firms() if f.firm_name == "Bessemer Venture Partners"]
    [url] = firm.urls
    request = WebScraperInput(
        url=url,
        formats=["markdown"],
        actions=firm.actions,
        timeout_s=240,
        min_chars=VC_MIN_CHARS,
        backends=Context().scraper_backends,
    )

    page = web_scraper(request).output

    assert page.ok, page.failures
    companies = set(re.findall(r"bvp\.com/portfolio/([a-z0-9-]+)", page.markdown))
    assert len(companies) > 40  # 24 before clicking Load More (68 in December 2026)
