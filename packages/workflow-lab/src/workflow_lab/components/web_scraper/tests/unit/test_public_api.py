"""Package exports: the entry point and its models only."""

import workflow_lab.components.web_scraper as web_scraper


def test_public_api():
    expected = {"PageAction", "WebScraperInput", "WebScraperOutput", "web_scraper"}
    assert set(web_scraper.__all__) == expected
    assert all(hasattr(web_scraper, name) for name in expected)
