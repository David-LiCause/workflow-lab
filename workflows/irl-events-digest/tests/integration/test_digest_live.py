"""Integration tests for digest: one source at a time against the real site and model.

Checks the contract (it runs, the source is read, calls are reported), not output quality.
Run: `uv run pytest -m integration workflows/irl-events-digest`
Needs the local browser and OPENROUTER_API_KEY; the blocked sites also need BRIGHTDATA_API_KEY and
BRIGHTDATA_ZONE, and cost about $0.0015 a page. Fails without them.
"""

from __future__ import annotations

import pytest

from irl_events_digest.context import Context
from irl_events_digest.digest.graph import build_graph
from irl_events_digest.digest.sources import SOURCES

pytestmark = pytest.mark.integration


def read_live(name: str, tmp_path, record_property) -> None:
    source = next(s for s in SOURCES if s.name == name)
    context = Context(
        storage_root=str(tmp_path / "storage"),
        database_url=f"sqlite:///{tmp_path}/live.db",
        send_email=False,
    )

    state = build_graph([source]).invoke({}, context=context)
    record_property("cost_usd", sum(m.cost_usd for m in state.get("metrics", [])))

    assert not state.get("errors")
    assert state["sources"][source.name]["read"]
    assert sum(m.llm_calls for m in state["metrics"]) >= 1


def test_one_source_live(tmp_path, require_openrouter_key, record_property) -> None:
    read_live("mit_open_learning", tmp_path, record_property)


@pytest.mark.parametrize("name", ["harvard_book_store", "mit_museum"])
def test_a_blocked_source_live(
    name: str, tmp_path, require_env, require_openrouter_key, record_property
) -> None:
    require_env("BRIGHTDATA_API_KEY", "BRIGHTDATA_ZONE")
    read_live(name, tmp_path, record_property)
