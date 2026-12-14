"""web_scraper implementation. See ``README.md``."""

from __future__ import annotations

import asyncio
import hashlib
import time
from collections.abc import Coroutine
from concurrent.futures import ThreadPoolExecutor
from typing import Any, TypeVar

from workflow_lab.metrics import Metrics, Result

from .backends import BrightDataFetcher, Crawl4AIFetcher, Fetcher
from .component_signature import WebScraperInput, WebScraperOutput
from .errors import BackendError
from .validation import validate

R = TypeVar("R")


def web_scraper(input: WebScraperInput) -> Result[WebScraperOutput]:
    """Fetch a page as Markdown, HTML and/or a screenshot, escalating when a backend fails.

    Tries each backend in ``backends`` in turn: by default a local headless browser (Crawl4AI),
    then Bright Data's Web Unlocker. A backend fails when it errors or returns an invalid page (an
    HTTP error, a bot-challenge page, content under ``min_chars``, or no ``required_selector``),
    and the next one is tried. If every backend fails, ``ok`` is false and ``failures`` says why.

    Bright Data needs ``BRIGHTDATA_API_KEY`` and ``BRIGHTDATA_ZONE``; without them it fails like
    any other backend. A missing ``scraper`` extra raises ``ImportError``.
    """
    start = time.perf_counter()
    fetchers = _fetchers(input)
    output = _run_sync(_scrape(input, fetchers))
    metrics = Metrics(
        cost_usd=sum(f.cost_usd for f in fetchers.values()),
        duration_s=time.perf_counter() - start,
        service_calls={name: f.calls for name, f in fetchers.items() if f.calls},
    )
    return Result(output=output, metrics=metrics)


def _fetchers(input: WebScraperInput) -> dict[str, Fetcher]:
    """One fresh fetcher per backend; each counts its calls and cost for the metrics."""
    return {
        "crawl4ai": Crawl4AIFetcher(user_agent=input.user_agent),
        "brightdata": BrightDataFetcher(),
    }


async def _scrape(input: WebScraperInput, fetchers: dict[str, Fetcher]) -> WebScraperOutput:
    failures: list[str] = []
    for name in dict.fromkeys(input.backends):  # each backend once, in order
        try:
            page = await fetchers[name].fetch(input)
        except BackendError as exc:
            failures.append(f"{name}: {exc}")
            continue
        problems = validate(input, page)
        if problems:
            failures.append(f"{name}: {'; '.join(problems)}")
            continue
        return page.model_copy(
            update={"ok": True, "content_sha256": _content_hash(page), "failures": failures}
        )
    return WebScraperOutput(ok=False, url=input.url, failures=failures)


def _content_hash(page: WebScraperOutput) -> str:
    """SHA-256 of the captured content (markdown preferred, else html), for change detection."""
    content = page.markdown if page.markdown is not None else (page.html or "")
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def _run_sync(coro: Coroutine[Any, Any, R]) -> R:
    """Run ``coro`` to completion, also when called from inside a running event loop."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    with ThreadPoolExecutor(max_workers=1) as pool:  # a loop is running here: use a fresh one
        return pool.submit(asyncio.run, coro).result()
