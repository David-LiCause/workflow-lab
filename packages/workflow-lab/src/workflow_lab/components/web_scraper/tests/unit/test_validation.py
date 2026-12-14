"""validate() rules (R14-R18)."""

from workflow_lab.components.web_scraper import WebScraperInput, WebScraperOutput
from workflow_lab.components.web_scraper.validation import validate


def page(markdown="x" * 50, html=None, status=200) -> WebScraperOutput:
    return WebScraperOutput(
        ok=True,
        url="https://x.test",
        final_url="https://x.test",
        status=status,
        backend="crawl4ai",
        markdown=markdown,
        html=html,
    )


def inp(**kwargs) -> WebScraperInput:
    return WebScraperInput(url="https://x.test", **{"min_chars": 0, **kwargs})


def test_r14_valid_page_has_no_problems():
    assert validate(inp(min_chars=10), page()) == []


def test_r15_http_error_status():
    assert any("404" in p for p in validate(inp(), page(status=404)))


def test_r16_challenge_page_detected():
    problems = validate(inp(), page(markdown="Just a moment... please wait"))
    assert any("challenge" in p for p in problems)


def test_r17_too_short():
    problems = validate(inp(min_chars=100), page(markdown="tiny"))
    assert any("too short" in p for p in problems)


def test_r18_required_selector_missing_and_present():
    input = inp(required_selector=".card")
    assert validate(input, page(html="<div class='nope'></div>"))
    assert validate(input, page(html="<div class='card'></div>")) == []


def test_r17_html_used_when_no_markdown():
    problems = validate(inp(min_chars=5), page(markdown=None, html="<p>hi</p>"))
    assert not any("too short" in p for p in problems)
