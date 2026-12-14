"""Live Bright Data call. Fails unless BRIGHTDATA_API_KEY and BRIGHTDATA_ZONE are set.

Uses one markdown request (billed against the free tier).
"""

import pytest

from workflow_lab.components.web_scraper import WebScraperInput, web_scraper

pytestmark = pytest.mark.integration


def test_live_unlock_example_com(require_env):
    require_env("BRIGHTDATA_API_KEY", "BRIGHTDATA_ZONE")
    result = web_scraper(
        WebScraperInput(
            url="https://example.com", formats=["markdown"], min_chars=0, backends=["brightdata"]
        )
    )
    out = result.output
    assert out.ok and out.backend == "brightdata" and out.status == 200
    assert "This domain is for use in documentation examples" in out.markdown
    assert result.metrics.service_calls == {"brightdata": 1}
    assert result.metrics.cost_usd > 0
