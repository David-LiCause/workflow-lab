"""Real Crawl4AI primary + mocked Bright Data fallback: the full escalation path.

Bright Data is mocked (no request is sent), but the test still requires the Bright Data env vars
so that the whole escalation setup is known to be configured.
"""

import importlib

import httpx
import pytest

from workflow_lab.components.web_scraper import WebScraperInput, web_scraper
from workflow_lab.components.web_scraper.backends import BrightDataFetcher, Crawl4AIFetcher

pytestmark = pytest.mark.integration

impl = importlib.import_module("workflow_lab.components.web_scraper.web_scraper")


def unlocked(request: httpx.Request) -> httpx.Response:
    return httpx.Response(
        200, text="# Unlocked\n" + "real content " * 50, headers={"x-brd-status-code": "200"}
    )


def test_blocked_page_escalates_to_brightdata(site, require_env, monkeypatch):
    require_env("BRIGHTDATA_API_KEY", "BRIGHTDATA_ZONE")
    client = httpx.AsyncClient(transport=httpx.MockTransport(unlocked))
    fetchers = {
        "crawl4ai": Crawl4AIFetcher(),
        "brightdata": BrightDataFetcher(api_key="k", zone="z", client=client),
    }
    monkeypatch.setattr(impl, "_fetchers", lambda _: fetchers)

    url = f"{site}/blocked"
    result = web_scraper(WebScraperInput(url=url, formats=["markdown"], min_chars=0, timeout_s=30))

    out = result.output
    assert out.ok and out.backend == "brightdata"
    assert out.markdown.startswith("# Unlocked")
    assert out.failures and out.failures[0].startswith("crawl4ai: ")
    assert result.metrics.service_calls == {"crawl4ai": 1, "brightdata": 1}
