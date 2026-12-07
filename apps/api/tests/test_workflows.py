"""Workflows routes against a temp workspace: a langgraph.json, a README and SQLite files.

The graph entry points at the real `healthtech_news_events` package (installed in the
workspace), so discovery, its `Context` and `draw_mermaid()` run for real; env vars point the
Context at temp files.
"""

import json
import sqlite3
from pathlib import Path

import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient

from workflow_lab_api.contracts.workflows import Dashboard, TableRows, WorkflowDetail
from workflow_lab_api.main import app
from workflow_lab_api.workflows import database
from workflow_lab_api.workflows.dashboards import CountBy, LatestFile, build_dashboard

WORKFLOW_ID = "healthtech_news_collect"
README = """# healthtech-news-events

Tracks **funding rounds** and layoffs, from [news sites](https://example.com).

More detail here.
"""
EVENTS = [
    ("a|funding|2026-10-02", "Acme Health", "funding", "2026-10-02", "Acme raises", 5_000_000),
    ("b|layoff|2026-10-20", "Bolt Care", "layoff", "2026-10-20", "Bolt cuts 10%", None),
    ("c|funding|2026-11-05", "Cora_Bio", "funding", "2026-11-05", "Cora raises", 2_000_000),
]

client = TestClient(app)


def _make_db(path: Path) -> None:
    path.parent.mkdir(parents=True)
    with sqlite3.connect(path) as conn:
        conn.execute(
            "CREATE TABLE events (key TEXT PRIMARY KEY, company TEXT, event_type TEXT,"
            " event_date DATE, headline TEXT, amount_usd BIGINT)"
        )
        conn.executemany("INSERT INTO events VALUES (?, ?, ?, ?, ?, ?)", EVENTS)
        conn.execute("CREATE TABLE review_queue (item INTEGER PRIMARY KEY, reason TEXT)")
        conn.execute("INSERT INTO review_queue VALUES (1, 'low confidence')")


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    project = tmp_path / "workflows" / "healthtech-news-events"
    (project / "src" / "healthtech_news_events").mkdir(parents=True)
    (project / "README.md").write_text(README)
    (tmp_path / "langgraph.json").write_text(
        json.dumps(
            {
                "dependencies": ["./workflows/healthtech-news-events"],
                "graphs": {WORKFLOW_ID: "healthtech_news_events.collect.graph:graph"},
            }
        )
    )
    monkeypatch.setenv("WORKFLOW_LAB_ROOT", str(tmp_path))
    # Relative to the workspace root, like the Context defaults.
    monkeypatch.setenv("HEALTHTECH_NEWS_EVENTS_DATABASE_URL", "sqlite:///data/db/news/events.db")
    monkeypatch.setenv("HEALTHTECH_NEWS_EVENTS_STORAGE_ROOT", "data/storage/news")
    return tmp_path


@pytest.fixture
def db_path(workspace) -> Path:
    path = workspace / "data" / "db" / "news" / "events.db"
    _make_db(path)
    return path


def test_list_workflows(workspace):
    [workflow] = client.get("/api/workflows").json()
    assert workflow == {
        "id": WORKFLOW_ID,
        "project": "healthtech-news-events",
        "name": "Healthtech news events: Collect",
        "description": "Tracks funding rounds and layoffs, from news sites.",
    }


def test_detail_lists_tables_and_graph(db_path):
    detail = WorkflowDetail.model_validate(client.get(f"/api/workflows/{WORKFLOW_ID}").json())
    assert detail.readme == README
    assert "scrape_healthcaredive" in detail.graph_mermaid
    assert [(t.name, t.row_count) for t in detail.tables] == [("events", 3), ("review_queue", 1)]
    assert [c.name for c in detail.tables[0].columns][:3] == ["key", "company", "event_type"]


def test_detail_without_database_has_no_tables(workspace):
    detail = client.get(f"/api/workflows/{WORKFLOW_ID}").json()
    assert detail["tables"] == []
    path = f"/api/workflows/{WORKFLOW_ID}/tables/events"
    assert client.get(path).status_code == 404


def test_rows_page_in_primary_key_order(db_path):
    path = f"/api/workflows/{WORKFLOW_ID}/tables/events"
    page = TableRows.model_validate(client.get(path, params={"page": 2, "page_size": 2}).json())
    assert page.total == 3
    assert [r["key"] for r in page.rows] == ["c|funding|2026-11-05"]
    assert (page.page, page.page_size) == (2, 2)


@pytest.mark.parametrize(
    ("search", "keys"),
    [
        ("ACME", ["a|funding|2026-10-02"]),  # case-insensitive
        ("funding", ["a|funding|2026-10-02", "c|funding|2026-11-05"]),
        ("10%", ["b|layoff|2026-10-20"]),  # % is literal, not a wildcard
        ("a_b", ["c|funding|2026-11-05"]),  # _ is literal
        ("5000000", ["a|funding|2026-10-02"]),  # non-text columns are searched too
    ],
)
def test_rows_search(db_path, search, keys):
    path = f"/api/workflows/{WORKFLOW_ID}/tables/events"
    body = client.get(path, params={"search": search}).json()
    assert [r["key"] for r in body["rows"]] == keys
    assert body["total"] == len(keys)


@pytest.mark.parametrize(
    "path",
    [
        "/api/workflows/nope",
        "/api/workflows/nope/tables/x",
        "/api/workflows/nope/dashboard",
        f"/api/workflows/{WORKFLOW_ID}/tables/missing",
    ],
)
def test_unknown_ids_404(db_path, path):
    assert client.get(path).status_code == 404


def test_database_opens_read_only(db_path):
    engine = database.readonly_engine(f"sqlite:///{db_path}")
    with engine.connect() as conn, pytest.raises(sa.exc.OperationalError, match="readonly"):
        conn.execute(sa.text("DELETE FROM events"))


def test_dashboard(db_path):
    response = client.get(f"/api/workflows/{WORKFLOW_ID}/dashboard")
    dashboard = Dashboard.model_validate(response.json())
    widgets = {w.title: w for w in dashboard.widgets}
    assert widgets["Events"].value == 3
    assert widgets["Companies"].value == 3
    assert widgets["Funding raised (USD)"].value == 7_000_000
    assert widgets["In review queue"].value == 1
    by_month = widgets["Events by month"]
    assert by_month.categories == ["funding", "layoff"]
    assert by_month.data == [
        {"month": "2026-10", "funding": 1, "layoff": 1},
        {"month": "2026-11", "funding": 1, "layoff": 0},
    ]
    recent = widgets["Recent events"]
    assert [r["company"] for r in recent.rows] == ["Cora_Bio", "Bolt Care", "Acme Health"]
    assert all(w.error is None for w in dashboard.widgets)


def test_dashboard_before_first_run_reports_errors(workspace):
    dashboard = client.get(f"/api/workflows/{WORKFLOW_ID}/dashboard").json()
    assert dashboard["widgets"]
    assert all("run the workflow first" in w["error"] for w in dashboard["widgets"])


def test_count_by_json_list_and_latest_file(tmp_path):
    path = tmp_path / "companies.db"
    with sqlite3.connect(path) as conn:
        conn.execute("CREATE TABLE companies (key TEXT PRIMARY KEY, sources JSON)")
        conn.executemany(
            "INSERT INTO companies VALUES (?, ?)",
            [("a", '["vc_x", "report"]'), ("b", '["vc_x"]'), ("c", "[]")],
        )
    storage_root = tmp_path / "storage"
    (storage_root / "digests").mkdir(parents=True)
    (storage_root / "digests" / "digest_2026-11-01.md").write_text("old")
    (storage_root / "digests" / "digest_2026-11-08.md").write_text("# New")

    from workflow_lab.components.storage import Storage

    specs = [
        CountBy("By source", "companies", "sources", label="Companies", json_list=True),
        LatestFile("Latest digest", "digests/digest_*.md"),
        LatestFile("Missing", "reports/*.md"),
    ]
    with database.connect(f"sqlite:///{path}") as conn:
        dashboard = build_dashboard("x", conn, Storage(storage_root), specs)
    by_source, digest, missing = dashboard.widgets
    assert by_source.data == [
        {"name": "vc_x", "Companies": 2},
        {"name": "report", "Companies": 1},
    ]
    assert (digest.content, digest.source) == ("# New", "digests/digest_2026-11-08.md")
    assert missing.error == "No file matching reports/*.md yet"
