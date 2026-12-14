# web_scraper

## 1. Purpose

Fetch a web page, including JavaScript-rendered content, as Markdown, HTML and/or a screenshot.
A local headless browser (Crawl4AI) is tried first; if it fails or the page looks blocked, the
fetch escalates to a Bright Data Web Unlocker fallback. It returns pages, not extracted records.

## 2. Interface

```python
class PageAction(BaseModel):  # frozen
    kind: Literal["scroll_to_bottom", "scroll_until_stable", "click_until_gone", "wait_for"]
    selector: str | None = None  # CSS selector (click_until_gone, wait_for)
    text: str | None = None  # visible label to click (click_until_gone)
    js: str | None = None  # JS condition (wait_for)
    max_iterations: int = 20  # >= 1; cap for click_until_gone and scroll_until_stable


class WebScraperInput(BaseModel):
    url: str
    formats: list[Literal["markdown", "html", "screenshot"]] = ["markdown", "html"]  # not empty
    actions: list[PageAction] = []
    required_selector: str | None = None
    min_chars: int = 1500  # >= 0
    timeout_s: float = 60.0  # > 0
    render: bool = True  # run JavaScript (Crawl4AI)
    user_agent: str | None = None  # Crawl4AI; None keeps the browser's own
    backends: list[Literal["crawl4ai", "brightdata"]] = ["crawl4ai", "brightdata"]  # not empty


class WebScraperOutput(BaseModel):
    ok: bool
    url: str
    final_url: str | None = None
    status: int | None = None
    backend: Literal["crawl4ai", "brightdata"] | None = None
    fetched_at: datetime | None = None  # UTC
    markdown: str | None = None
    html: str | None = None
    screenshot_png: bytes | None = None
    content_sha256: str | None = None
    warnings: list[str] = []
    failures: list[str] = []


def web_scraper(input: WebScraperInput) -> Result[WebScraperOutput]: ...
```

Internal (not exported): `Crawl4AIFetcher`, `BrightDataFetcher` (in `backends/`), `validate`
(in `validation.py`), and `BackendError` / `BackendUnavailable` (in `errors.py`).

## 3. Inputs and outputs

- `formats`: which of `markdown`, `html`, `screenshot` to capture. Only the requested formats are
  filled in on the output.
- `backends`: tried in order; each next one only when the ones before fail.
- `web_scraper` always returns an output. With `ok` true it holds one valid page; with `ok` false
  only `url` and `failures` are set, so a result is never partial.
- `Result.metrics`: `cost_usd` (Bright Data requests), `duration_s`, and `service_calls`
  (requests per backend that made any, e.g. `{"crawl4ai": 1, "brightdata": 2}`).

## 4. Behavior rules

### Escalation (`web_scraper`)

- **R1** The first backend in `backends` is called first and its page is returned when it is
  valid. A page that needed no escalation has no `failures`.
- **R2** Backends run in the order given, each at most once (repeats are ignored). Backends not
  listed are never called.
- **R3** Each call builds fresh backends (a new browser, a new HTTP client), so calls share no
  state.
- **R4** A `BackendError` (including `BackendUnavailable`) from a backend is recorded in
  `failures` and the next backend is tried.
- **R5** A page with validation problems (R14 to R18) is recorded in `failures` and the next
  backend is tried.
- **R6** Each failure is recorded as `<backend>: <reason>`, in order. A valid page that follows
  failures keeps them in `failures`.
- **R7** `ok` is true on a valid page. `warnings` holds the backend's own notes (R22, R30).
- **R8** If every backend fails, the output has `ok=False`, the `url`, and every failure. Nothing
  is raised.
- **R9** Any other exception from a backend (such as `ImportError` for a missing extra)
  propagates unchanged.
- **R10** `content_sha256` is the SHA-256 hex digest (UTF-8) of the markdown if it is not `None`,
  else of the HTML (empty string if neither).
- **R11** `web_scraper` is sync. Called from inside a running event loop (an async LangGraph
  node), it runs the fetch on a fresh loop in a worker thread.
- **R12** `backends` and `formats` must be non-empty and use known names; otherwise the input
  raises `ValidationError`.
- **R13** `WebScraperInput` defaults to `backends=["crawl4ai", "brightdata"]`,
  `formats=["markdown", "html"]`, `min_chars=1500`, `timeout_s=60` and no actions.

### Validation (`validate`)

- **R14** A result with no problems gives `[]`.
- **R15** HTTP status 400 or higher is a problem (`HTTP status <n>`).
- **R16** If the markdown (else the HTML) contains a bot-challenge phrase, case-insensitive, it is a
  problem (`looks like a bot-challenge page`). Phrases: `just a moment...`, `attention required`,
  `verify you are human`, `enable javascript and cookies to continue`.
- **R17** Content shorter than `request.min_chars` is a problem (`content too short`). Length is
  measured on the markdown, else the HTML.
- **R18** When `required_selector` is set and the result has HTML, the selector is a problem if
  absent. This is a substring check on the selector without its leading `.` or `#`, not a real CSS
  match.

### Crawl4AI backend (`Crawl4AIFetcher`)

- **R19** The request becomes Crawl4AI run options: `page_timeout` is `timeout_s` in milliseconds
  and `screenshot` is true only when `screenshot` is in `formats`.
- **R20** `scroll_to_bottom` turns on full-page scanning; `click_until_gone` adds JS that clicks
  the selector until it disappears or `max_iterations` is reached; `wait_for` waits for
  `css:<selector>` or a JS condition.
- **R20a** `click_until_gone` with `text` clicks the first visible element whose label equals
  `text`, ignoring case and surrounding space, among `selector` if set, else among buttons, links
  and `[role=button]` elements. It stops when no such element is left or `max_iterations` is
  reached.
- **R20b** `scroll_until_stable` adds JS that scrolls to the bottom, waits, and repeats until the
  page height has not changed for two scrolls in a row or `max_iterations` is reached. It is for
  infinite-scroll lists, where one pass of `scroll_to_bottom` loads only the first batch.
- **R21** If `required_selector` is set and no `wait_for` action exists, the backend waits for
  `css:<required_selector>` before capturing HTML.
- **R22** Crawl4AI takes one `wait_for`. The first is used; extra `wait_for` actions are dropped and
  a warning says so.
- **R23** `PageAction(kind="click_until_gone")` without a selector or text, and
  `PageAction(kind="wait_for")` without a selector or JS condition, raise `ValidationError`.
- **R24** The Crawl4AI page carries only the requested formats. `final_url` is the redirected URL
  when there is one, else the requested URL. `backend` is `"crawl4ai"`, cost is 0, and each fetch
  counts as one `crawl4ai` service call.
- **R25** If `crawl4ai` is not installed, `fetch` raises `ImportError` that points to the
  `scraper` extra. It is a setup error and is not escalated.
- **R26** An unsuccessful crawl, or any exception from the browser (timeout, launch failure,
  unreachable host), raises `BackendError`.
- **R27** `render=False` turns JavaScript off; `user_agent` is passed to the browser, which is
  headless; the page cache is bypassed. Each fetch opens and closes its own browser.

### Bright Data backend (`BrightDataFetcher`)

- **R28** Each request is `POST https://api.brightdata.com/request` with `Authorization: Bearer
  <key>` and a JSON body of `zone`, `url`, `format: "raw"`, plus `data_format: "markdown"` for the
  Markdown call and `country` when set. Markdown and HTML are separate calls, so asking for both
  makes two. Each request sent counts as one `brightdata` service call and `$0.0015`.
- **R29** Markdown is requested only when `markdown` is in `formats`. HTML is requested when `html`
  is in `formats` or when markdown is not requested, so `("markdown",)` makes one call and
  `("html",)` or `("screenshot",)` makes one HTML call.
- **R30** Actions and screenshots are not supported. Each adds a warning, actions are ignored, and
  `screenshot_png` stays `None`.
- **R31** `status` is the target site's status from the `x-brd-status-code` header (falling back
  to the HTTP status). `final_url` equals the requested URL, since redirects are not reported.
- **R32** An `x-brd-error` header raises `BackendError` that includes `x-brd-error-code`. Any
  non-200 HTTP response (bad key, unknown zone) raises `BackendError` with the status. A target
  4xx/5xx is not an error here: it comes back as a result and R15 decides whether to escalate.
- **R33** Timeouts and connection errors (`httpx.HTTPError`) raise `BackendError`.
- **R34** Credentials come from `BRIGHTDATA_API_KEY` and `BRIGHTDATA_ZONE`. If either is
  missing, the backend raises `BackendUnavailable` naming both variables, so it is recorded as a
  failure (R4).
- **R35** If `httpx` is not installed, importing the package still works and the backend raises
  `ImportError` that points to the `scraper` extra (R9).

### Package

- **R36** The package exports `web_scraper`, `WebScraperInput`, `WebScraperOutput` and
  `PageAction`.

## 5. Errors

| Raised | When |
| --- | --- |
| `ValidationError` | Bad input: unknown backend or format, empty lists, malformed actions (R12, R23) |
| `ImportError` | `crawl4ai` or `httpx` missing (R25, R35). Not escalated |

A failed fetch is not an error: it is recorded in `failures` (R4 to R8).

## 6. Config and dependencies

- Optional extra `scraper`: `crawl4ai>=0.8.7` (earlier versions have critical CVEs) and `httpx`.
  Install with `uv sync --extra scraper`, then run `uv run crawl4ai-setup` once to download
  Chromium.
- Env vars (Bright Data fallback only): `BRIGHTDATA_API_KEY`, `BRIGHTDATA_ZONE`. See
  `.env.example`. The component reads the environment and does not load `.env` itself.
- Tests: unit tests use fakes and `httpx.MockTransport`. Integration tests need Chromium and are
  deselected by default (`uv run pytest -m integration`); the live Bright Data test also needs the
  env vars and uses free-tier quota.
- Setup and cost notes for Bright Data: `docs/brightdata-setup.md`.

## 7. Out of scope

Saving snapshots (use the `storage` client), extracting records from pages, per-domain rate
limiting, `robots.txt` checks, retries with backoff, per-site config (callers pass per-site
settings in the input), and extra backends such as Zyte or Firecrawl.
