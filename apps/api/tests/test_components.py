"""Components routes read the real `components` package."""

from fastapi.testclient import TestClient

from workflow_factory_api.catalog import extra_name, summary_line
from workflow_factory_api.contracts.catalog import CatalogDetail, CatalogSummary
from workflow_factory_api.main import app

client = TestClient(app)


def test_lists_every_component():
    components = [CatalogSummary.model_validate(c) for c in client.get("/api/components").json()]
    by_name = {c.name: c for c in components}
    assert set(by_name) == {
        "email_sender",
        "fda_device_clearances",
        "sec_form_d",
        "text_to_structured_data",
        "web_research",
        "web_scraper",
    }
    assert by_name["email_sender"].extra == "email"
    assert by_name["text_to_structured_data"].extra == "llm"
    assert by_name["web_research"].extra == "llm"
    assert by_name["web_scraper"].extra == "scraper"
    assert all(c.summary.endswith(".") for c in components)


def test_detail_has_readme_spec_and_signatures():
    detail = CatalogDetail.model_validate(client.get("/api/components/web_scraper").json())
    assert detail.extra == "scraper"
    assert detail.readme.startswith("# web_scraper")
    assert detail.spec.startswith("# web_scraper")
    assert "WebScraperInput" in {s.name for s in detail.signatures}


def test_entry_point_signatures():
    detail = CatalogDetail.model_validate(client.get("/api/components/web_scraper").json())
    sigs = {s.name: s.signature for s in detail.signatures}
    assert sigs["web_scraper"] == "(input: WebScraperInput) -> Result[WebScraperOutput]"
    detail = CatalogDetail.model_validate(
        client.get("/api/components/text_to_structured_data").json()
    )
    assert "text_to_structured_data" in {s.name for s in detail.signatures}


def test_unknown_id_404():
    assert client.get("/api/components/nope").status_code == 404


def test_summary_line_and_extra():
    readme = "# x\n\nFirst sentence here. Second\nsentence.\n\nInstall: `uv sync --extra db`."
    assert summary_line(readme) == "First sentence here."
    assert extra_name(readme) == "db"
    assert extra_name("# x\n\nNo extras.") is None
    with_header = "---\nrequires_evals: false  # a comment.\n---\n\n# x\n\n## Description\n\nIt."
    assert summary_line(with_header) == "It."
