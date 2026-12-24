"""Checks that a fetched page is real content, not a block page or empty shell."""

from __future__ import annotations

from .component_signature import WebScraperInput, WebScraperOutput

CHALLENGE_SIGNATURES = (
    "just a moment...",
    "attention required",
    "verify you are human",
    "enable javascript and cookies to continue",
)


def validate(input: WebScraperInput, page: WebScraperOutput) -> list[str]:
    """Return a list of problems. An empty list means the page is valid."""
    problems: list[str] = []
    if page.status is not None and page.status >= 400:
        problems.append(f"HTTP status {page.status}")
    text = (page.markdown or page.html or "").lower()
    if any(sig in text for sig in CHALLENGE_SIGNATURES):
        problems.append("looks like a bot-challenge page")
    if len(text) < input.min_chars:
        problems.append(f"content too short ({len(text)} < {input.min_chars} chars)")
    if input.required_selector and page.html is not None:
        # A substring stand-in for a real CSS-selector check.
        if input.required_selector.lstrip(".#") not in page.html:
            problems.append(f"required selector not found: {input.required_selector}")
    return problems
