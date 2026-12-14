---
requires_integration_tests: true  # talks to an API, website or database
requires_evals: false  # an AI model produces the output
---

# web_scraper

## Description

Fetch a web page, including JavaScript-rendered content, as Markdown, HTML and/or a screenshot.
A local headless browser (Crawl4AI) goes first; if it fails or the page looks like a bot-challenge
page, the fetch escalates to a Bright Data Web Unlocker fallback. Rules are in
[SPEC.md](SPEC.md).

## Use cases

- Fetch news sites, listing pages or company sites that need JavaScript, as Markdown ready for an LLM.
- Get past bot checks by escalating to Bright Data only when the local browser fails.
- Scroll or click "load more" before capturing the page, with page actions.

## Interface

<!-- interface:start (generated: standards/conformance-tests/component_interface.py) -->

```python
def web_scraper(input: WebScraperInput) -> Result[WebScraperOutput]
```

Fetch a page as Markdown, HTML and/or a screenshot, escalating when a backend fails.

Tries each backend in ``backends`` in turn: by default a local headless browser (Crawl4AI),
then Bright Data's Web Unlocker. A backend fails when it errors or returns an invalid page (an
HTTP error, a bot-challenge page, content under ``min_chars``, or no ``required_selector``),
and the next one is tried. If every backend fails, ``ok`` is false and ``failures`` says why.

Bright Data needs ``BRIGHTDATA_API_KEY`` and ``BRIGHTDATA_ZONE``; without them it fails like
any other backend. A missing ``scraper`` extra raises ``ImportError``.

**Input:** `WebScraperInput`

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `url` | `str` | required | The page to fetch. |
| `formats` | `list[Literal['markdown', 'html', 'screenshot']]` (min length 1) | `<lambda>()` | What to capture: any of markdown, html, screenshot. Only these are filled in. |
| `actions` | `list[PageAction]` | `list()` | Browser steps run before capture, in order (Crawl4AI only). |
| `required_selector` | `str \| None` | `None` | A CSS selector that must be on the page; Crawl4AI waits for it first. Checked as a substring of the HTML, not a real CSS match. |
| `min_chars` | `int` (>= 0) | `1500` | Shorter content (Markdown, else HTML) counts as a failed fetch. |
| `timeout_s` | `float` (> 0) | `60.0` | Page timeout, in seconds. |
| `render` | `bool` | `True` | Run JavaScript in the browser (Crawl4AI). |
| `user_agent` | `str \| None` | `None` | Browser user agent (Crawl4AI); None keeps the browser's own. |
| `backends` | `list[Literal['crawl4ai', 'brightdata']]` (min length 1) | `<lambda>()` | Backends to try, in order; each next one only when the ones before fail. crawl4ai is a local headless browser; brightdata is Bright Data's paid Web Unlocker. |

**Output:** `WebScraperOutput`, in `Result.output`, next to the standard `Result.metrics`

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `ok` | `bool` | required | True if a backend returned a valid page. |
| `url` | `str` | required | The requested URL. |
| `final_url` | `str \| None` | `None` | The URL after redirects (Bright Data doesn't report them). |
| `status` | `int \| None` | `None` | The page's HTTP status. |
| `backend` | `Literal['crawl4ai', 'brightdata'] \| None` | `None` | The backend that produced the page. |
| `fetched_at` | `datetime \| None` | `None` | When the page was fetched, in UTC. |
| `markdown` | `str \| None` | `None` | The page as Markdown, if requested. |
| `html` | `str \| None` | `None` | The page's HTML, if requested. |
| `screenshot_png` | `bytes \| None` | `None` | A full-page PNG screenshot, if requested (Crawl4AI only). |
| `content_sha256` | `str \| None` | `None` | SHA-256 of the Markdown (else the HTML), for spotting changed pages. |
| `warnings` | `list[str]` | `list()` | Notes from the backend, e.g. actions Bright Data ignored. |
| `failures` | `list[str]` | `list()` | Why each backend tried before this one failed, as '<backend>: <reason>'. When ok is false, why every backend failed. |

<!-- interface:end -->

A page that can't be fetched is not an error: `ok` is false and `failures` says why each backend
failed. `Result.metrics` reports `cost_usd` (Bright Data, $0.0015 per request) and
`service_calls`, e.g. `{"crawl4ai": 1, "brightdata": 2}`.

| `PageAction` | Crawl4AI | Bright Data |
| --- | --- | --- |
| `PageAction(kind="scroll_to_bottom")` | Scrolls to load lazy content | Ignored, with a warning |
| `PageAction(kind="scroll_until_stable", max_iterations=20)` | Scrolls until the page stops growing (infinite scroll) or the cap is hit | Ignored, with a warning |
| `PageAction(kind="click_until_gone", selector="button.more")` | Clicks until the element is gone or the cap is hit | Ignored, with a warning |
| `PageAction(kind="click_until_gone", text="Load more")` | Clicks the visible button or link with that label (optionally within `selector`) until none is left | Ignored, with a warning |
| `PageAction(kind="wait_for", selector=".item")` or `PageAction(kind="wait_for", js="window.ready")` | Waits for it (only the first is used) | Ignored, with a warning |

Known behavior:

- Each call opens and closes its own browser, so calls share nothing. Cap parallel calls if you
  run many at once (each is a Chromium process).
- Crawl4AI has its own anti-bot check: a very small page (a few dozen visible characters) can
  fail as "blocked" and escalate. Set `required_selector` so the page is fully rendered first.
- Web Unlocker does not report redirects, so `final_url` equals `url` for that backend.
- The `required_selector` validation is a substring check, not a real CSS match.

## Dependencies

- **Install:** `uv sync --extra scraper`, then once: `uv run crawl4ai-setup` (downloads Chromium;
  if Playwright complains about a missing browser build, re-run it)
- **Packages:** `crawl4ai`, `httpx`
- **Components:** none
- **Env vars and services:** Bright Data Web Unlocker for the fallback: `BRIGHTDATA_API_KEY` and
  `BRIGHTDATA_ZONE` (see `.env.example`; load them into your shell, since the component does not
  read `.env`). Without them the fallback fails and says so in `failures`. Leave it out with
  `backends=["crawl4ai"]`. Costs and sign-up: [docs/brightdata-setup.md](docs/brightdata-setup.md).

Integration tests use real Chromium, a local server, one Crawl4AI fetch of `https://example.com`
and one Bright Data request (free tier) to the same page. They fail, rather than skip, when
Chromium or the Bright Data env vars are missing.

## Example

```python
from workflow_lab.components.web_scraper import PageAction, WebScraperInput, web_scraper

result = web_scraper(
    WebScraperInput(
        url="https://example.com/portfolio",
        formats=["markdown"],  # one Bright Data request instead of two if it escalates
        actions=[PageAction(kind="click_until_gone", text="Load more")],
        required_selector=".portfolio-item",
        min_chars=500,
    )
)

page = result.output
if page.ok:
    print(page.backend, page.status, page.markdown)
else:
    print("failed:", page.failures)
result.metrics  # cost_usd, duration_s, service_calls
```

To keep a snapshot, write the page with the `storage` client, for example
`Storage("data").write_text(f"snapshots/{host}_{date}.md", page.markdown)`.

## Using it in LangGraph

A thin node: read from state, call the component, return a state update.

```python
from typing import TypedDict

from langgraph.graph import StateGraph

from workflow_lab.components.web_scraper import WebScraperInput, web_scraper


class State(TypedDict, total=False):
    url: str
    markdown: str
    content_sha256: str
    scrape_error: str | None


def scrape_page(state: State) -> dict:
    page = web_scraper(WebScraperInput(url=state["url"], formats=["markdown"])).output
    if not page.ok:
        return {"scrape_error": "; ".join(page.failures)}
    return {"markdown": page.markdown, "content_sha256": page.content_sha256, "scrape_error": None}


graph = StateGraph(State)
graph.add_node("scrape_page", scrape_page)
```
