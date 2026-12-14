"""Find the workspace's workflows from `langgraph.json`.

Each graph entry (`"<package>.<workflow>.graph:graph"`) maps to a project folder (the
`dependencies` folder whose `src/` holds the package), that project's README, and the package's
`Context`, which gives the workflow's database URL and storage root.
"""

from __future__ import annotations

import importlib
import json
import os
import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

from workflow_lab_api.components.catalog import without_header

ROOT_VAR = "WORKFLOW_LAB_ROOT"


class UnknownWorkflowError(LookupError):
    pass


@dataclass(frozen=True)
class WorkflowEntry:
    id: str  # graph id in langgraph.json
    module: str  # e.g. "healthtech_news_events.collect.graph"
    attr: str  # e.g. "graph"
    package: str  # e.g. "healthtech_news_events"
    workflow: str  # e.g. "collect"
    project: str  # e.g. "healthtech-news-events"
    project_dir: Path

    @property
    def name(self) -> str:
        return f"{_humanize(self.project)}: {_humanize(self.workflow)}"

    @property
    def readme(self) -> str:
        """The project README, without its `---` header block."""
        path = self.project_dir / "README.md"
        return without_header(path.read_text(encoding="utf-8")) if path.is_file() else ""

    @property
    def description(self) -> str:
        return readme_summary(self.readme)


def _humanize(slug: str) -> str:
    text = slug.replace("-", " ").replace("_", " ")
    return text[:1].upper() + text[1:]


def readme_summary(readme: str) -> str:
    """First paragraph after the H1, as plain text."""
    paragraph: list[str] = []
    for line in readme.splitlines():
        stripped = line.strip()
        if stripped.startswith("#") or stripped.startswith("```"):
            if paragraph:
                break
            continue
        if not stripped:
            if paragraph:
                break
            continue
        paragraph.append(stripped)
    text = " ".join(paragraph)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)  # links → their text
    return text.replace("**", "").replace("`", "")


def workspace_root() -> Path:
    """`WORKFLOW_LAB_ROOT`, else the nearest folder with `langgraph.json` above the cwd or here."""
    if env := os.environ.get(ROOT_VAR):
        return Path(env).resolve()
    for start in (Path.cwd(), Path(__file__).resolve()):
        for folder in (start, *start.parents):
            if (folder / "langgraph.json").is_file():
                return folder
    raise FileNotFoundError("No langgraph.json found; set WORKFLOW_LAB_ROOT to the workspace root")


@cache
def load_registry(root: Path) -> dict[str, WorkflowEntry]:
    config = json.loads((root / "langgraph.json").read_text(encoding="utf-8"))
    project_dirs = [(root / dep).resolve() for dep in config.get("dependencies", [])]
    entries: dict[str, WorkflowEntry] = {}
    for graph_id, target in config.get("graphs", {}).items():
        module, _, attr = target.partition(":")
        parts = module.split(".")
        package = parts[0]
        project_dir = next(
            (d for d in project_dirs if (d / "src" / package).is_dir()), root / "workflows"
        )
        entries[graph_id] = WorkflowEntry(
            id=graph_id,
            module=module,
            attr=attr or "graph",
            package=package,
            workflow=parts[1] if len(parts) > 2 else package,
            project=project_dir.name,
            project_dir=project_dir,
        )
    return entries


def get_entry(root: Path, workflow_id: str) -> WorkflowEntry:
    try:
        return load_registry(root)[workflow_id]
    except KeyError:
        raise UnknownWorkflowError(workflow_id) from None


def load_context(entry: WorkflowEntry) -> Any:
    """The workflow's `Context()` with its defaults: env vars, then `data/` paths."""
    return importlib.import_module(f"{entry.package}.context").Context()


@cache
def graph_mermaid(entry: WorkflowEntry) -> str:
    """Mermaid source of the compiled graph, or "" if the graph module can't be imported."""
    try:
        graph = getattr(importlib.import_module(entry.module), entry.attr)
        return graph.get_graph().draw_mermaid()
    except Exception:  # noqa: BLE001 - a broken workflow shouldn't break the page
        return ""


def resolve_database_url(url: str, root: Path) -> str:
    """Make a relative SQLite path absolute against the workspace root."""
    prefix = "sqlite:///"
    if url.startswith(prefix) and not url.startswith(prefix + "/"):
        path = url[len(prefix) :]
        if path and path != ":memory:":
            return prefix + str((root / path).resolve())
    return url


def resolve_storage_root(storage_root: str, root: Path) -> str:
    """Make a relative local storage root absolute against the workspace root."""
    if "://" in storage_root or os.path.isabs(os.path.expanduser(storage_root)):
        return storage_root
    return str((root / storage_root).resolve())
