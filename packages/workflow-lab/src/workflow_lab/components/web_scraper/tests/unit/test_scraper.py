"""web_scraper(): escalation, failures, hashing, metrics and the sync call (R1-R11)."""

import asyncio
import hashlib
import importlib

import pytest

from workflow_lab.components.web_scraper import WebScraperInput, WebScraperOutput, web_scraper
from workflow_lab.components.web_scraper.errors import BackendError

# The module, not the function the package exports under the same name.
impl = importlib.import_module("workflow_lab.components.web_scraper.web_scraper")

GOOD = "real content " * 200
URL = "https://x.test"


class FakeFetcher:
    def __init__(
        self,
        name: str,
        markdown: str | None = GOOD,
        html: str | None = None,
        error: Exception | None = None,
        cost: float = 0.0,
    ) -> None:
        self.name = name
        self.markdown, self.html, self.error, self.cost = markdown, html, error, cost
        self.calls = 0
        self.cost_usd = 0.0
        self.seen: WebScraperInput | None = None

    async def fetch(self, input: WebScraperInput) -> WebScraperOutput:
        self.calls += 1
        self.cost_usd += self.cost
        self.seen = input
        if self.error:
            raise self.error
        return WebScraperOutput(
            ok=True,
            url=input.url,
            final_url=input.url,
            status=200,
            backend=self.name,
            markdown=self.markdown,
            html=self.html,
            warnings=[f"{self.name} note"],
        )


def failing(name: str) -> FakeFetcher:
    return FakeFetcher(name, error=BackendError("boom"))


@pytest.fixture
def use(monkeypatch):
    """Make web_scraper use the given fake backends."""

    def install(crawl4ai: FakeFetcher, brightdata: FakeFetcher) -> None:
        fakes = {"crawl4ai": crawl4ai, "brightdata": brightdata}
        monkeypatch.setattr(impl, "_fetchers", lambda _: fakes)

    return install


def scrape(**kwargs) -> WebScraperOutput:
    return web_scraper(WebScraperInput(url=URL, **kwargs)).output


def test_r1_r7_first_backend_used(use):
    use(FakeFetcher("crawl4ai"), FakeFetcher("brightdata"))
    out = scrape()
    assert (out.ok, out.backend, out.failures) == (True, "crawl4ai", [])
    assert out.warnings == ["crawl4ai note"]


def test_r2_backends_run_in_the_given_order_each_once(use):
    a, b = failing("crawl4ai"), FakeFetcher("brightdata")
    use(a, b)
    assert scrape(backends=["brightdata", "crawl4ai", "brightdata"]).backend == "brightdata"
    assert (a.calls, b.calls) == (0, 1)


def test_r2_only_the_listed_backends_run(use):
    a, b = failing("crawl4ai"), FakeFetcher("brightdata")
    use(a, b)
    out = scrape(backends=["crawl4ai"])
    assert not out.ok and b.calls == 0


def test_r4_escalates_on_backend_error(use):
    use(failing("crawl4ai"), FakeFetcher("brightdata"))
    out = scrape()
    assert out.backend == "brightdata"
    assert out.failures == ["crawl4ai: boom"]


def test_r5_escalates_on_challenge_page(use):
    use(FakeFetcher("crawl4ai", markdown="Just a moment... " * 200), FakeFetcher("brightdata"))
    out = scrape()
    assert out.backend == "brightdata"
    assert out.failures == ["crawl4ai: looks like a bot-challenge page"]


def test_r8_every_backend_failed_is_an_output_not_an_error(use):
    use(failing("crawl4ai"), failing("brightdata"))
    out = scrape()
    assert out.ok is False
    assert out.url == URL and out.backend is None and out.markdown is None
    assert out.failures == ["crawl4ai: boom", "brightdata: boom"]


def test_r9_other_errors_propagate(use):
    use(FakeFetcher("crawl4ai", error=ImportError("no crawl4ai")), FakeFetcher("brightdata"))
    with pytest.raises(ImportError):
        scrape()


def test_r10_content_hash_is_sha256_of_markdown(use):
    use(FakeFetcher("crawl4ai"), FakeFetcher("brightdata"))
    assert scrape().content_sha256 == hashlib.sha256(GOOD.encode("utf-8")).hexdigest()


def test_r10_content_hash_falls_back_to_html(use):
    html = "<p>" + "real content " * 200 + "</p>"
    use(FakeFetcher("crawl4ai", markdown=None, html=html), FakeFetcher("brightdata"))
    assert scrape().content_sha256 == hashlib.sha256(html.encode("utf-8")).hexdigest()


def test_r11_works_inside_a_running_event_loop(use):
    use(FakeFetcher("crawl4ai"), FakeFetcher("brightdata"))

    async def node() -> WebScraperOutput:
        return scrape()

    assert asyncio.run(node()).ok


def test_input_reaches_the_backend(use):
    a = FakeFetcher("crawl4ai")
    use(a, FakeFetcher("brightdata"))
    scrape(required_selector=".item", min_chars=5, formats=["markdown"])
    assert (a.seen.required_selector, a.seen.min_chars, a.seen.formats) == (
        ".item",
        5,
        ["markdown"],
    )


def test_reports_metrics(use):
    use(failing("crawl4ai"), FakeFetcher("brightdata", cost=0.003))
    metrics = web_scraper(WebScraperInput(url=URL)).metrics
    assert metrics.cost_usd == pytest.approx(0.003)
    assert metrics.service_calls == {"crawl4ai": 1, "brightdata": 1}
    assert metrics.duration_s > 0
    assert metrics.llm_calls == 0


def test_r3_backends_are_fresh_per_call():
    fetchers = impl._fetchers(WebScraperInput(url=URL, user_agent="ua"))
    assert set(fetchers) == {"crawl4ai", "brightdata"}
    assert fetchers["crawl4ai"].user_agent == "ua"
    assert fetchers is not impl._fetchers(WebScraperInput(url=URL))
