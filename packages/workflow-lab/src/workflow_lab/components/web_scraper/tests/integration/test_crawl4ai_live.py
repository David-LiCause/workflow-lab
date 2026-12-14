"""Real-browser tests of the default backend against a local server. Run: pytest -m integration"""

import pytest

from workflow_lab.components.web_scraper import PageAction, WebScraperInput, web_scraper

pytestmark = pytest.mark.integration


def scrape(site: str, path: str, **kwargs):
    """Crawl4AI only, no fallback, no length check unless given."""
    input = WebScraperInput(
        url=f"{site}{path}", backends=["crawl4ai"], **{"min_chars": 0, "timeout_s": 60, **kwargs}
    )
    return web_scraper(input).output


def test_renders_javascript_content(site):
    out = scrape(site, "/list", required_selector=".portfolio-item", timeout_s=30)
    assert out.ok and out.status == 200 and out.backend == "crawl4ai"
    assert 'class="portfolio-item"' in out.html  # absent from the static HTML
    assert "Company 1 " in out.markdown
    assert out.content_sha256 and not out.failures


def test_click_until_gone_loads_everything(site):
    out = scrape(
        site, "/list", actions=[PageAction(kind="click_until_gone", selector="button.load-more")]
    )
    assert out.html.count('class="portfolio-item"') == 15
    assert "<button" not in out.html


def test_click_until_gone_by_text(site):
    out = scrape(
        site, "/text-button", actions=[PageAction(kind="click_until_gone", text="load more")]
    )
    assert out.html.count('class="portfolio-item"') == 15  # hidden twin was skipped


def test_scroll_until_stable_loads_infinite_scroll(site):
    out = scrape(site, "/scroll", actions=[PageAction(kind="scroll_until_stable")], timeout_s=90)
    assert out.html.count('class="portfolio-item"') == 40  # starts with 10


def test_screenshot_is_png(site):
    out = scrape(
        site, "/list", formats=["screenshot"], required_selector=".portfolio-item", timeout_s=30
    )
    assert out.screenshot_png.startswith(b"\x89PNG")
    assert out.markdown is None and out.html is None


def test_unreachable_host_is_a_failure():
    out = web_scraper(
        WebScraperInput(url="http://127.0.0.1:9/", backends=["crawl4ai"], timeout_s=10)
    ).output
    assert not out.ok and out.failures[0].startswith("crawl4ai: ")


def test_blocked_page_rejected_without_fallback(site):
    # Crawl4AI's own anti-bot detection (or our validator) rejects the challenge page.
    out = scrape(site, "/blocked", timeout_s=30)
    assert not out.ok
    assert any(word in out.failures[0].lower() for word in ("anti-bot", "challenge"))
