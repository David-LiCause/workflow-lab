"""Integration test for digest: one source against the real site and model.

Checks the contract (it runs, the source is read, calls are reported), not output quality.
Run: `uv run pytest -m integration workflows/irl-events-digest`
Needs the local browser and Claude credentials; fails without them.
"""

from __future__ import annotations

import pytest

from irl_events_digest.context import Context
from irl_events_digest.digest.graph import build_graph
from irl_events_digest.digest.sources import SOURCES

pytestmark = pytest.mark.integration


def test_one_source_live(tmp_path, require_anthropic_credentials) -> None:
    source = next(s for s in SOURCES if s.name == "mit_open_learning")
    context = Context(
        storage_root=str(tmp_path / "storage"),
        database_url=f"sqlite:///{tmp_path}/live.db",
        send_email=False,
    )

    state = build_graph([source]).invoke({}, context=context)

    assert not state.get("errors")
    assert state["sources"][source.name]["read"]
    assert sum(m.llm_calls for m in state["metrics"]) >= 1
