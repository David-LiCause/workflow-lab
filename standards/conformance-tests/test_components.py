"""Conformance tests: every component follows standards/docs/component.md and the template.

Run: `make conformance-test`. Each test runs once per component; a failure names the component and
what to fix.
"""

from __future__ import annotations

import ast
import importlib
import importlib.util
import inspect
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel, ConfigDict, ValidationError

ROOT = Path(__file__).resolve().parents[2]
COMPONENTS_DIR = ROOT / "packages/workflow-lab/src/workflow_lab/components"
TEMPLATE_README = ROOT / "standards/templates/component/{{name}}/README.md.jinja"
INTERFACE_TOOL = ROOT / "standards/conformance-tests/component_interface.py"

_spec = importlib.util.spec_from_file_location("component_interface", INTERFACE_TOOL)
interface = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(interface)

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


def entry_point_of(name: str) -> Any:
    """The component's one public function, or fail pointing at test_one_entry_point."""
    module = importlib.import_module(f"workflow_lab.components.{name}")
    functions = interface.entry_points(module)
    if len(functions) != 1:
        pytest.fail(f"{name}: no single entry point; see test_one_entry_point")
    return functions[0]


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


def test_one_entry_point(name: str) -> None:
    module = importlib.import_module(f"workflow_lab.components.{name}")
    functions = [f.__name__ for f in interface.entry_points(module)]
    assert len(functions) == 1, (
        f"{name}: must export exactly one function, its entry point, in __all__. Found: "
        f"{functions}. Split extra operations into their own components, and move stateful "
        "resources into clients (standards/docs/client.md)."
    )
    assert functions == [name], (
        f"{name}: the entry point must have the component's name: {name}(), not {functions[0]}()"
    )


def test_exports_are_models_or_errors(name: str) -> None:
    """Besides the entry point, __all__ holds only Pydantic models and exceptions."""
    module = importlib.import_module(f"workflow_lab.components.{name}")
    other = [
        export
        for export in module.__all__
        if not inspect.isfunction(obj := getattr(module, export))
        and not (inspect.isclass(obj) and issubclass(obj, BaseModel | BaseException))
    ]
    assert not other, (
        f"{name}: __all__ may hold only the entry point, Pydantic models and exceptions. "
        f"Not allowed: {other}"
    )


def test_entry_point_shape(name: str) -> None:
    fn = entry_point_of(name)
    found = interface.problems(fn)
    assert not found, (
        f"{name}: entry point {fn.__name__}() doesn't have the standard shape "
        f"(standards/docs/component.md): " + "; ".join(found)
    )


def test_readme_interface_current(name: str) -> None:
    fn = entry_point_of(name)
    if interface.problems(fn):
        pytest.fail(f"{name}: fix the entry point first; see test_entry_point_shape")
    text = (component_dir(name) / "README.md").read_text()
    if interface.START not in text or interface.END not in text:
        pytest.fail(f"{name}: README.md Interface section needs the markers from the template")
    assert interface.update(text, fn) == text, (
        f"{name}: README.md Interface section is out of date. Run: "
        "uv run python standards/conformance-tests/component_interface.py"
    )
