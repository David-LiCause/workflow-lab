"""Components routes read the real `components` package."""

import pytest
from fastapi.testclient import TestClient

import clients
from workflow_lab_api.components import catalog
from workflow_lab_api.components.catalog import extra_name, summary_line
from workflow_lab_api.contracts.components import (
    ComponentDetail,
    ComponentEvals,
    ComponentSummary,
)
from workflow_lab_api.main import app

client = TestClient(app)


def test_lists_every_component():
    components = [ComponentSummary.model_validate(c) for c in client.get("/api/components").json()]
    by_name = {c.name: c for c in components}
    assert set(by_name) == {"email_sender", "text_to_structured_data", "web_scraper"}
    assert by_name["email_sender"].extra is None
    assert by_name["text_to_structured_data"].extra == "llm"
    assert by_name["web_scraper"].extra == "scraper"
    assert all(c.summary.endswith(".") for c in components)


def test_detail_has_readme_spec_and_signatures():
    detail = ComponentDetail.model_validate(client.get("/api/components/web_scraper").json())
    assert detail.extra == "scraper"
    assert detail.readme.startswith("# web_scraper")
    assert detail.spec.startswith("# web_scraper")
    assert "WebScraperInput" in {s.name for s in detail.signatures}


def test_class_signatures(monkeypatch):
    # No component exports a class with methods or an exception, so read a client's.
    monkeypatch.setattr(catalog, "components_pkg", clients)
    sigs = {s.name: s for s in catalog.signatures("storage")}
    assert "Storage" in sigs
    # self dropped, string annotations unquoted
    assert sigs["Storage.write_text"].signature == "(path: str, text: str) -> None"
    assert "PathEscapesRootError" not in sigs  # exceptions skipped


def test_entry_point_signatures():
    detail = ComponentDetail.model_validate(client.get("/api/components/web_scraper").json())
    sigs = {s.name: s.signature for s in detail.signatures}
    assert sigs["web_scraper"] == "(input: WebScraperInput) -> Result[WebScraperOutput]"
    detail = ComponentDetail.model_validate(
        client.get("/api/components/text_to_structured_data").json()
    )
    assert "text_to_structured_data" in {s.name for s in detail.signatures}


def test_evals_not_built():
    evals = ComponentEvals.model_validate(client.get("/api/components/web_scraper/evals").json())
    assert evals.status == "not_built"
    assert evals.results == []
    assert "evals/" in evals.message


@pytest.mark.parametrize("path", ["/api/components/nope", "/api/components/nope/evals"])
def test_unknown_ids_404(path):
    assert client.get(path).status_code == 404


def test_summary_line_and_extra():
    readme = "# x\n\nFirst sentence here. Second\nsentence.\n\nInstall: `uv sync --extra db`."
    assert summary_line(readme) == "First sentence here."
    assert extra_name(readme) == "db"
    assert extra_name("# x\n\nNo extras.") is None
    with_header = "---\nrequires_evals: false  # a comment.\n---\n\n# x\n\n## Description\n\nIt."
    assert summary_line(with_header) == "It."
