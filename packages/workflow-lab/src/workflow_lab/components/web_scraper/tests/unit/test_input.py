"""WebScraperInput defaults and PageAction checks (R12, R13, R23)."""

import pytest
from pydantic import ValidationError

from workflow_lab.components.web_scraper import PageAction, WebScraperInput


def test_r13_defaults():
    input = WebScraperInput(url="https://x.test")
    assert input.backends == ["crawl4ai", "brightdata"]
    assert input.formats == ["markdown", "html"]
    assert (input.min_chars, input.timeout_s, input.render) == (1500, 60.0, True)
    assert input.actions == [] and input.required_selector is None


@pytest.mark.parametrize(
    "kwargs",
    [{"backends": []}, {"backends": ["zyte"]}, {"formats": []}, {"formats": ["pdf"]}],
)
def test_r12_bad_backends_or_formats_rejected(kwargs):
    with pytest.raises(ValidationError):
        WebScraperInput(url="https://x.test", **kwargs)


@pytest.mark.parametrize(
    "kwargs",
    [{"kind": "click_until_gone"}, {"kind": "wait_for"}, {"kind": "hover"}],
)
def test_r23_malformed_actions_rejected(kwargs):
    with pytest.raises(ValidationError):
        PageAction(**kwargs)


def test_r23_well_formed_actions():
    assert PageAction(kind="click_until_gone", text="Load more").text == "Load more"
    assert PageAction(kind="wait_for", js="window.ready").js == "window.ready"
    assert PageAction(kind="scroll_until_stable").max_iterations == 20
