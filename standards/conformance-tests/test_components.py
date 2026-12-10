"""Conformance tests: every component follows standards/docs/component.md and the template.

Run: `make conformance-test`. Each test runs once per component; a failure names the component and
what to fix.
"""

from __future__ import annotations

import ast
import importlib
import inspect
import typing
from pathlib import Path

import pytest
from pydantic import BaseModel, ConfigDict, ValidationError

from workflow_lab.metrics import Result

ROOT = Path(__file__).resolve().parents[2]
COMPONENTS_DIR = ROOT / "packages/workflow-lab/src/workflow_lab/components"
TEMPLATE_README = ROOT / "standards/templates/component/{{name}}/README.md.jinja"

COMPONENTS = sorted(p.name for p in COMPONENTS_DIR.iterdir() if (p / "__init__.py").is_file())


class Header(BaseModel):
    """The README header: which test types the component needs."""

    model_config = ConfigDict(extra="forbid")

    requires_integration_tests: bool
    requires_evals: bool


# --- helpers ---------------------------------------------------------------------------------


def split_header(text: str) -> tuple[dict[str, str] | None, str]:
    """Split a README into its `---` header (as key/value strings) and the body."""
    if not text.startswith("---\n"):
        return None, text
    end = text.find("\n---\n", 4)
    if end == -1:
        return None, text
    header = {}
    for line in text[4:end].splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            key, _, value = line.partition(":")
            header[key.strip()] = value.strip()
    return header, text[end + 5 :]


def sections(body: str) -> list[tuple[str, str]]:
    """The README's `##` sections as (title, content), ignoring headings inside code blocks."""
    found: list[tuple[str, list[str]]] = []
    in_code = False
    for line in body.splitlines():
        if line.startswith("```"):
            in_code = not in_code
        if not in_code and line.startswith("## "):
            found.append((line[3:].strip(), []))
        elif found:
            found[-1][1].append(line)
    return [(title, "\n".join(lines).strip()) for title, lines in found]


REQUIRED_SECTIONS = [title for title, _ in sections(split_header(TEMPLATE_README.read_text())[1])]


def component_dir(name: str) -> Path:
    return COMPONENTS_DIR / name


def python_files(folder: Path) -> list[Path]:
    return sorted(p for p in folder.rglob("*.py") if "__pycache__" not in p.parts)


def header_of(name: str) -> Header:
    """The component's parsed header, or fail pointing at test_readme_header."""
    readme = component_dir(name) / "README.md"
    raw = split_header(readme.read_text())[0] if readme.is_file() else None
    try:
        return Header.model_validate(raw or {})
    except ValidationError:
        pass
    pytest.fail(f"{name}: README.md header is missing or invalid; see test_readme_header")


def has_test_function(path: Path) -> bool:
    tree = ast.parse(path.read_text())
    return any(
        isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef) and node.name.startswith("test")
        for node in ast.walk(tree)
    )


def marks_integration(path: Path) -> bool:
    """True if the module sets `pytestmark = pytest.mark.integration`."""
    for node in ast.parse(path.read_text()).body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "pytestmark" for t in node.targets
        ):
            return "integration" in ast.unparse(node.value)
    return False


# --- tests -----------------------------------------------------------------------------------

pytestmark = pytest.mark.parametrize("name", COMPONENTS)


def test_required_files(name: str) -> None:
    required = ("__init__.py", f"{name}.py", "README.md")
    missing = [f for f in required if not (component_dir(name) / f).is_file()]
    assert not missing, f"{name}: missing {', '.join(missing)}"


def test_readme_header(name: str) -> None:
    readme = component_dir(name) / "README.md"
    if not readme.is_file():
        pytest.fail(f"{name}: no README.md")
    raw = split_header(readme.read_text())[0]
    if raw is None:
        pytest.fail(
            f"{name}: README.md has no header. Start it with a `---` block holding "
            "requires_integration_tests and requires_evals (true/false)."
        )
    try:
        Header.model_validate(raw)
    except ValidationError as e:
        errors = "; ".join(f"{'.'.join(map(str, err['loc']))}: {err['msg']}" for err in e.errors())
    else:
        return
    pytest.fail(f"{name}: README.md header is invalid: {errors}")


def test_readme_sections(name: str) -> None:
    readme = component_dir(name) / "README.md"
    if not readme.is_file():
        pytest.fail(f"{name}: no README.md")
    text = readme.read_text()
    found = sections(split_header(text)[1])
    titles = [title for title, _ in found]
    assert titles == REQUIRED_SECTIONS, (
        f"{name}: README.md sections must be, in order: {REQUIRED_SECTIONS}. Found: {titles}"
    )
    empty = [title for title, content in found if not content]
    assert not empty, f"{name}: README.md sections are empty: {empty}"
    assert "TODO" not in text, f"{name}: README.md still has a TODO"


def test_unit_tests(name: str) -> None:
    files = [
        p for p in python_files(component_dir(name) / "tests/unit") if p.name.startswith("test_")
    ]
    assert any(has_test_function(p) for p in files), (
        f"{name}: needs unit tests in tests/unit/test_*.py"
    )


def test_integration_tests(name: str) -> None:
    folder = component_dir(name) / "tests/integration"
    files = [p for p in python_files(folder) if p.name.startswith("test_")]
    if header_of(name).requires_integration_tests:
        assert files and all(has_test_function(p) for p in files), (
            f"{name}: requires_integration_tests is true, so it needs tests in "
            "tests/integration/test_*.py"
        )
        unmarked = [p.name for p in files if not marks_integration(p)]
        assert not unmarked, (
            f"{name}: set `pytestmark = pytest.mark.integration` in {', '.join(unmarked)}"
        )
    else:
        assert not files, (
            f"{name}: has tests/integration/ but requires_integration_tests is false. "
            "Fix the header or remove the folder."
        )


def test_evals(name: str) -> None:
    files = [p for p in python_files(component_dir(name) / "evals") if p.name.startswith("eval_")]
    if header_of(name).requires_evals:
        assert files, f"{name}: requires_evals is true, so it needs evals/eval_{name}.py"
    else:
        assert not files, (
            f"{name}: has evals/ but requires_evals is false. Fix the header or remove the folder."
        )


def test_no_langgraph_imports(name: str) -> None:
    offenders = []
    for path in python_files(component_dir(name)):
        for node in ast.walk(ast.parse(path.read_text())):
            modules = (
                [a.name for a in node.names]
                if isinstance(node, ast.Import)
                else [node.module or ""]
                if isinstance(node, ast.ImportFrom)
                else []
            )
            if any(m == "langgraph" or m.startswith("langgraph.") for m in modules):
                offenders.append(str(path.relative_to(component_dir(name))))
    assert not offenders, f"{name}: components must not import langgraph: {offenders}"


def test_public_api(name: str) -> None:
    init = component_dir(name) / "__init__.py"
    tree = ast.parse(init.read_text())
    has_all = any(
        isinstance(node, ast.Assign)
        and any(getattr(t, "id", None) == "__all__" for t in node.targets)
        for node in tree.body
    )
    assert has_all, f"{name}: __init__.py must define __all__"
    module = importlib.import_module(f"workflow_lab.components.{name}")
    missing = [n for n in module.__all__ if not hasattr(module, n)]
    assert not missing, f"{name}: __all__ lists names that don't exist: {missing}"


def test_function_signatures(name: str) -> None:
    """Public functions take one Pydantic input and return Result[Output]. Classes are skipped."""
    module = importlib.import_module(f"workflow_lab.components.{name}")
    bad = []
    for attr in module.__all__:
        obj = getattr(module, attr, None)
        if not inspect.isfunction(obj):
            continue
        params = list(inspect.signature(obj).parameters.values())
        hints = typing.get_type_hints(obj)
        param_type = hints.get(params[0].name) if len(params) == 1 else None
        returns = hints.get("return")
        if not (
            inspect.isclass(param_type)
            and issubclass(param_type, BaseModel)
            and inspect.isclass(returns)
            and issubclass(returns, Result)
        ):
            bad.append(f"{attr}{inspect.signature(obj)}")
    assert not bad, (
        f"{name}: public functions must take one input (a Pydantic model) and return "
        f"Result[Output] from workflow_lab.metrics: {bad}"
    )
