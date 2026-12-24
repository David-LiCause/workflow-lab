"""Tests for WORKFLOW_ROOT: pointing the workflow conformance tests at another repo."""

import importlib.util
import json
import shutil
from pathlib import Path
from types import ModuleType

import pytest

REPO = Path(__file__).resolve().parents[1]
INTERFACE = REPO / "standards/conformance-tests/workflow_interface.py"


def load_interface() -> ModuleType:
    """A fresh copy of workflow_interface, so it reads WORKFLOW_ROOT as it is now."""
    spec = importlib.util.spec_from_file_location("_workflow_interface_under_test", INTERFACE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def make_repo(root: Path, projects: list[str]) -> Path:
    """A repo laid out like one that includes workflow-lab as a submodule."""
    for project in projects:
        (root / "workflows" / project).mkdir(parents=True)
        (root / "workflows" / project / "pyproject.toml").write_text("")
    (root / "workflows" / "notes").mkdir()  # no pyproject.toml: not a project
    config = {"dependencies": ["./workflow-lab", *(f"./workflows/{p}" for p in projects)]}
    (root / "langgraph.json").write_text(json.dumps(config))
    return root


def test_unset_checks_this_repo(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("WORKFLOW_ROOT", raising=False)
    interface = load_interface()
    assert interface.ROOT == interface.STANDARDS_ROOT == REPO
    assert interface.WORKFLOWS_DIR == REPO / "workflows"


def test_empty_value_checks_this_repo(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WORKFLOW_ROOT", "")
    assert load_interface().ROOT == REPO


def test_other_repo_projects_and_config(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    other = make_repo(tmp_path / "private", ["beta-flow", "alpha-flow"])
    monkeypatch.setenv("WORKFLOW_ROOT", str(other))
    interface = load_interface()
    assert interface.ROOT == other.resolve()
    assert interface.STANDARDS_ROOT == REPO  # standards and templates still come from here
    assert interface.projects() == ["alpha-flow", "beta-flow"]
    assert interface.package_dir("alpha-flow") == other / "workflows/alpha-flow/src/alpha_flow"
    assert "./workflows/alpha-flow" in interface.langgraph_config()["dependencies"]


def test_relative_path_resolves_from_cwd(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    make_repo(tmp_path, ["alpha-flow"])
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("WORKFLOW_ROOT", ".")
    assert load_interface().ROOT == tmp_path.resolve()


@pytest.mark.parametrize("missing", ["workflows", "langgraph.json"])
def test_folder_without_workflows_fails(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, missing: str
) -> None:
    make_repo(tmp_path, ["alpha-flow"])
    target = tmp_path / missing
    shutil.rmtree(target) if target.is_dir() else target.unlink()
    monkeypatch.setenv("WORKFLOW_ROOT", str(tmp_path))
    with pytest.raises(FileNotFoundError, match=missing):
        load_interface()
