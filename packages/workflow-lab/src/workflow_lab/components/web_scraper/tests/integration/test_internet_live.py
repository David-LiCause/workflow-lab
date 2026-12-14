"""One real-internet fetch with the default Crawl4AI backend. Run: pytest -m integration

Uses https://example.com (IANA's documentation page, meant for this) with no fallback, so a
failure is Crawl4AI's and no Bright Data request is made.
"""

import hashlib

import pytest

from workflow_lab.components.web_scraper import WebScraperInput, web_scraper

pytestmark = pytest.mark.integration

URL = "https://example.com"


def test_fetches_example_com_with_crawl4ai():
    # min_chars=0 and a required selector: the page is tiny, and Crawl4AI's anti-bot check can
    # reject tiny pages that are not fully rendered yet (see README "Known behavior").
    input = WebScraperInput(
        url=URL,
        formats=["markdown"],
        required_selector="p",
        min_chars=0,
        timeout_s=30,
        backends=["crawl4ai"],
    )

    out = web_scraper(input).output

    assert out.ok and out.backend == "crawl4ai"
    assert out.status == 200
    assert "This domain is for use in documentation examples" in out.markdown
    assert out.final_url.rstrip("/") == URL
    assert out.content_sha256 == hashlib.sha256(out.markdown.encode("utf-8")).hexdigest()
    assert not out.warnings and not out.failures
