"""Conformance tests: every workflow project follows standards/docs/workflow.md and the template.

Run: `make conformance-test`. Each test runs once per project under workflows/; a failure names
the project and what to fix. README and test-file helpers are shared with test_components.py.

To check another repo's workflows, set WORKFLOW_ROOT to its root (see standards/docs/workflow.md).
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest
from pydantic import BaseModel, ConfigDict, ValidationError

HERE = Path(__file__).parent


def _load(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(f"_conformance_{name}", HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


interface = _load("workflow_interface")
shared = _load("test_components")  # README parsing and test-file helpers

TEMPLATE_README = (
    interface.STANDARDS_ROOT / "standards/templates/workflow/{{project}}/README.md.jinja"
)
REQUIRED_SECTIONS = [
    title for title, _ in shared.sections(shared.split_header(TEMPLATE_README.read_text())[1])
]
WORKFLOW_FILES = ("__init__.py", "__main__.py", "graph.py", "state.py", "nodes.py")


class Header(BaseModel):
    """The README header: which test types the project needs."""

    model_config = ConfigDict(extra="forbid")

    requires_integration_tests: bool
    requires_evals: bool


# --- helpers ---------------------------------------------------------------------------------


def project_dir(project: str) -> Path:
    return interface.WORKFLOWS_DIR / project


def header_of(project: str) -> Header:
    """The project's parsed header, or fail pointing at test_readme_header."""
    readme = project_dir(project) / "README.md"
    raw = shared.split_header(readme.read_text())[0] if readme.is_file() else None
    try:
        return Header.model_validate(raw or {})
    except ValidationError:
        pass
    pytest.fail(f"{project}: README.md header is missing or invalid; see test_readme_header")


def workflows_of(project: str) -> list[str]:
    """The project's workflows, or fail pointing at test_required_files."""
    names = interface.workflow_names(project)
    if not names:
        pytest.fail(f"{project}: no workflow folder; see test_required_files")
    return names


# --- tests -----------------------------------------------------------------------------------

pytestmark = pytest.mark.parametrize("project", interface.projects())


def test_required_files(project: str) -> None:
    package = interface.package_dir(project)
    required = [
        project_dir(project) / "README.md",
        package / "__init__.py",
        package / "context.py",
        package / "models.py",
    ]
    names = interface.workflow_names(project)
    required += [package / w / f for w in names for f in WORKFLOW_FILES]
    missing = [str(p.relative_to(project_dir(project))) for p in required if not p.is_file()]
    assert names, f"{project}: needs a workflow folder, src/{package.name}/<workflow>/graph.py"
    assert not missing, f"{project}: missing {', '.join(missing)}"


def test_readme_header(project: str) -> None:
    readme = project_dir(project) / "README.md"
    if not readme.is_file():
        pytest.fail(f"{project}: no README.md")
    raw = shared.split_header(readme.read_text())[0]
    if raw is None:
        pytest.fail(
            f"{project}: README.md has no header. Start it with a `---` block holding "
            "requires_integration_tests and requires_evals (true/false)."
        )
    try:
        Header.model_validate(raw)
    except ValidationError as e:
        errors = "; ".join(f"{'.'.join(map(str, err['loc']))}: {err['msg']}" for err in e.errors())
    else:
        return
    pytest.fail(f"{project}: README.md header is invalid: {errors}")


def test_readme_sections(project: str) -> None:
    readme = project_dir(project) / "README.md"
    if not readme.is_file():
        pytest.fail(f"{project}: no README.md")
    text = readme.read_text()
    found = shared.sections(shared.split_header(text)[1])
    titles = [title for title, _ in found]
    assert titles == REQUIRED_SECTIONS, (
        f"{project}: README.md sections must be, in order: {REQUIRED_SECTIONS}. Found: {titles}"
    )
    empty = [title for title, content in found if not content]
    assert not empty, f"{project}: README.md sections are empty: {empty}"
    assert "TODO" not in text, f"{project}: README.md still has a TODO"


def test_registered(project: str) -> None:
    config = interface.langgraph_config()
    package = interface.package_of(project)
    assert f"./workflows/{project}" in config.get("dependencies", []), (
        f"{project}: add ./workflows/{project} to dependencies in langgraph.json"
    )
    targets = set(config.get("graphs", {}).values())
    unregistered = [w for w in workflows_of(project) if f"{package}.{w}.graph:graph" not in targets]
    assert not unregistered, f"{project}: add to graphs in langgraph.json: " + ", ".join(
        f'"{package}.{w}.graph:graph"' for w in unregistered
    )


def test_context_shape(project: str) -> None:
    found = interface.context_problems(interface.context_class(project))
    assert not found, (
        f"{project}: Context doesn't have the standard shape (standards/docs/workflow.md): "
        + "; ".join(found)
    )


def test_workflow_shape(project: str) -> None:
    context = interface.context_class(project)
    found = [
        f"{w}: {problem}"
        for w in workflows_of(project)
        for problem in interface.workflow_problems(interface.graph_module(project, w), context)
    ]
    assert not found, (
        f"{project}: doesn't have the standard shape (standards/docs/workflow.md): "
        + "; ".join(found)
    )


def test_unit_tests(project: str) -> None:
    files = [
        p
        for p in shared.python_files(project_dir(project) / "tests/unit")
        if p.name.startswith("test_")
    ]
    assert any(shared.has_test_function(p) for p in files), (
        f"{project}: needs unit tests in tests/unit/test_*.py"
    )


def test_integration_tests(project: str) -> None:
    folder = project_dir(project) / "tests/integration"
    files = [p for p in shared.python_files(folder) if p.name.startswith("test_")]
    if header_of(project).requires_integration_tests:
        assert files and all(shared.has_test_function(p) for p in files), (
            f"{project}: requires_integration_tests is true, so it needs tests in "
            "tests/integration/test_*.py"
        )
        unmarked = [p.name for p in files if not shared.marks_integration(p)]
        assert not unmarked, (
            f"{project}: set `pytestmark = pytest.mark.integration` in {', '.join(unmarked)}"
        )
    else:
        assert not files, (
            f"{project}: has tests/integration/ but requires_integration_tests is false. "
            "Fix the header or remove the folder."
        )


def test_evals(project: str) -> None:
    folder = project_dir(project) / "evals"
    files = {p.name for p in shared.python_files(folder) if p.name.startswith("eval_")}
    if header_of(project).requires_evals:
        missing = [f"eval_{w}.py" for w in workflows_of(project) if f"eval_{w}.py" not in files]
        assert not missing, (
            f"{project}: requires_evals is true, so it needs evals/{', evals/'.join(missing)}"
        )
    else:
        assert not files, (
            f"{project}: has evals/ but requires_evals is false. Fix the header or remove them."
        )


def test_readme_interface_current(project: str) -> None:
    if not interface.conforms(project):
        pytest.fail(f"{project}: fix the shape first; see test_context_shape, test_workflow_shape")
    text = (project_dir(project) / "README.md").read_text()
    if interface.START not in text or interface.END not in text:
        pytest.fail(f"{project}: README.md Interface section needs the markers from the template")
    assert interface.update(text, project) == text, (
        f"{project}: README.md Interface section is out of date. Run: "
        "uv run python standards/conformance-tests/workflow_interface.py"
    )
