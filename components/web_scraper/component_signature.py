"""web_scraper input and output types. See ``README.md``.

These two models, with the entry point's signature, are the component's interface. The README's
Interface section is generated from them, so every field needs a description. Both hold plain data
only (they must have a JSON schema).
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

OutputFormat = Literal["markdown", "html", "screenshot"]
Backend = Literal["crawl4ai", "brightdata"]


class PageAction(BaseModel):
    """A browser step run before the page is captured (Crawl4AI only; Bright Data ignores it)."""

    model_config = ConfigDict(frozen=True)

    kind: Literal["scroll_to_bottom", "scroll_until_stable", "click_until_gone", "wait_for"] = (
        Field(
            description="scroll_to_bottom: scroll once to load lazy content. scroll_until_stable: "
            "scroll until the page stops growing (infinite scroll). click_until_gone: click an "
            "element until it is gone (load more). wait_for: wait for a selector or JS condition."
        )
    )
    selector: str | None = Field(
        None, description="CSS selector to click (click_until_gone) or wait for (wait_for)."
    )
    text: str | None = Field(
        None,
        description="Visible label to click, e.g. 'Load more', ignoring case (click_until_gone).",
    )
    js: str | None = Field(None, description="JS condition to wait for (wait_for).")
    max_iterations: int = Field(
        20, ge=1, description="Most clicks or scrolls (click_until_gone, scroll_until_stable)."
    )

    @model_validator(mode="after")
    def _has_target(self) -> PageAction:
        if self.kind == "click_until_gone" and not (self.selector or self.text):
            raise ValueError("click_until_gone needs a selector or text")
        if self.kind == "wait_for" and not (self.selector or self.js):
            raise ValueError("wait_for needs a selector or js")
        return self


class WebScraperInput(BaseModel):
    """The page to fetch, what to capture, and when a fetch counts as valid."""

    url: str = Field(description="The page to fetch.")
    formats: list[OutputFormat] = Field(
        default_factory=lambda: ["markdown", "html"],
        min_length=1,
        description="What to capture: any of markdown, html, screenshot. Only these are filled in.",
    )
    actions: list[PageAction] = Field(
        default_factory=list,
        description="Browser steps run before capture, in order (Crawl4AI only).",
    )
    required_selector: str | None = Field(
        None,
        description="A CSS selector that must be on the page; Crawl4AI waits for it first. "
        "Checked as a substring of the HTML, not a real CSS match.",
    )
    min_chars: int = Field(
        1500, ge=0, description="Shorter content (Markdown, else HTML) counts as a failed fetch."
    )
    timeout_s: float = Field(60.0, gt=0, description="Page timeout, in seconds.")
    render: bool = Field(True, description="Run JavaScript in the browser (Crawl4AI).")
    user_agent: str | None = Field(
        None, description="Browser user agent (Crawl4AI); None keeps the browser's own."
    )
    backends: list[Backend] = Field(
        default_factory=lambda: ["crawl4ai", "brightdata"],
        min_length=1,
        description="Backends to try, in order; each next one only when the ones before fail. "
        "crawl4ai is a local headless browser; brightdata is Bright Data's paid Web Unlocker.",
    )


class WebScraperOutput(BaseModel):
    """The captured page, or, when every backend failed, why."""

    ok: bool = Field(description="True if a backend returned a valid page.")
    url: str = Field(description="The requested URL.")
    final_url: str | None = Field(
        None, description="The URL after redirects (Bright Data doesn't report them)."
    )
    status: int | None = Field(None, description="The page's HTTP status.")
    backend: Backend | None = Field(None, description="The backend that produced the page.")
    fetched_at: datetime | None = Field(None, description="When the page was fetched, in UTC.")
    markdown: str | None = Field(None, description="The page as Markdown, if requested.")
    html: str | None = Field(None, description="The page's HTML, if requested.")
    screenshot_png: bytes | None = Field(
        None, description="A full-page PNG screenshot, if requested (Crawl4AI only)."
    )
    content_sha256: str | None = Field(
        None,
        description="SHA-256 of the Markdown (else the HTML), for spotting changed pages.",
    )
    warnings: list[str] = Field(
        default_factory=list,
        description="Notes from the backend, e.g. actions Bright Data ignored.",
    )
    failures: list[str] = Field(
        default_factory=list,
        description="Why each backend tried before this one failed, as '<backend>: <reason>'. "
        "When ok is false, why every backend failed.",
    )
