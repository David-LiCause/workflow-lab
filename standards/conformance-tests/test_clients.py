"""Conformance tests: every client follows standards/docs/client.md and the template.

Run: `make conformance-test`. Each test runs once per client; a failure names the client and what
to fix. README and test-file helpers are shared with test_components.py.
"""

from __future__ import annotations

import ast
import importlib
import importlib.util
from pathlib import Path
from types import ModuleType

import pytest
from pydantic import BaseModel, ConfigDict, ValidationError

ROOT = Path(__file__).resolve().parents[2]
CLIENTS_DIR = ROOT / "packages/workflow-lab/src/workflow_lab/clients"
TEMPLATE_README = ROOT / "standards/templates/client/{{name}}/README.md.jinja"
HERE = Path(__file__).parent


def _load(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(f"_conformance_{name}", HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


interface = _load("client_interface")
shared = _load("test_components")  # README parsing and test-file helpers

CLIENTS = sorted(p.name for p in CLIENTS_DIR.iterdir() if (p / "__init__.py").is_file())


class Header(BaseModel):
    """The README header: clients have no evals, so only integration tests are declared."""

    model_config = ConfigDict(extra="forbid")

    requires_integration_tests: bool


REQUIRED_SECTIONS = [
    title for title, _ in shared.sections(shared.split_header(TEMPLATE_README.read_text())[1])
]


# --- helpers ---------------------------------------------------------------------------------


def client_dir(name: str) -> Path:
    return CLIENTS_DIR / name


def module_of(name: str) -> ModuleType:
    return importlib.import_module(f"workflow_lab.clients.{name}")


def header_of(name: str) -> Header:
    """The client's parsed header, or fail pointing at test_readme_header."""
    readme = client_dir(name) / "README.md"
    raw = shared.split_header(readme.read_text())[0] if readme.is_file() else None
    try:
        return Header.model_validate(raw or {})
    except ValidationError:
        pass
    pytest.fail(f"{name}: README.md header is missing or invalid; see test_readme_header")


def client_class_of(name: str) -> type:
    """The client's one public class, or fail pointing at test_one_client_class."""
    classes = interface.client_classes(module_of(name))
    if len(classes) != 1:
        pytest.fail(f"{name}: no single client class; see test_one_client_class")
    return classes[0]


def class_name_matches(cls: type, name: str) -> bool:
    """``Database`` for ``database``, ``WebBrowser`` for ``web_browser``, ``LLM`` for ``llm``."""
    return cls.__name__.lower() == name.replace("_", "")


# --- tests -----------------------------------------------------------------------------------

pytestmark = pytest.mark.parametrize("name", CLIENTS)


def test_required_files(name: str) -> None:
    required = ("__init__.py", f"{name}.py", "README.md")
    missing = [f for f in required if not (client_dir(name) / f).is_file()]
    assert not missing, f"{name}: missing {', '.join(missing)}"


def test_readme_header(name: str) -> None:
    readme = client_dir(name) / "README.md"
    if not readme.is_file():
        pytest.fail(f"{name}: no README.md")
    raw = shared.split_header(readme.read_text())[0]
    if raw is None:
        pytest.fail(
            f"{name}: README.md has no header. Start it with a `---` block holding "
            "requires_integration_tests (true/false)."
        )
    try:
        Header.model_validate(raw)
    except ValidationError as e:
        errors = "; ".join(f"{'.'.join(map(str, err['loc']))}: {err['msg']}" for err in e.errors())
    else:
        return
    pytest.fail(f"{name}: README.md header is invalid: {errors}")


def test_readme_sections(name: str) -> None:
    readme = client_dir(name) / "README.md"
    if not readme.is_file():
        pytest.fail(f"{name}: no README.md")
    text = readme.read_text()
    found = shared.sections(shared.split_header(text)[1])
    titles = [title for title, _ in found]
    assert titles == REQUIRED_SECTIONS, (
        f"{name}: README.md sections must be, in order: {REQUIRED_SECTIONS}. Found: {titles}"
    )
    empty = [title for title, content in found if not content]
    assert not empty, f"{name}: README.md sections are empty: {empty}"
    assert "TODO" not in text, f"{name}: README.md still has a TODO"


def test_unit_tests(name: str) -> None:
    files = [
        p
        for p in shared.python_files(client_dir(name) / "tests/unit")
        if p.name.startswith("test_")
    ]
    assert any(shared.has_test_function(p) for p in files), (
        f"{name}: needs unit tests in tests/unit/test_*.py"
    )


def test_integration_tests(name: str) -> None:
    folder = client_dir(name) / "tests/integration"
    files = [p for p in shared.python_files(folder) if p.name.startswith("test_")]
    if header_of(name).requires_integration_tests:
        assert files and all(shared.has_test_function(p) for p in files), (
            f"{name}: requires_integration_tests is true, so it needs tests in "
            "tests/integration/test_*.py"
        )
        unmarked = [p.name for p in files if not shared.marks_integration(p)]
        assert not unmarked, (
            f"{name}: set `pytestmark = pytest.mark.integration` in {', '.join(unmarked)}"
        )
    else:
        assert not files, (
            f"{name}: has tests/integration/ but requires_integration_tests is false. "
            "Fix the header or remove the folder."
        )


def test_no_evals(name: str) -> None:
    assert not (client_dir(name) / "evals").exists(), (
        f"{name}: clients have no evals; evals belong to the components that use them"
    )


def test_no_langgraph_imports(name: str) -> None:
    offenders = []
    for path in shared.python_files(client_dir(name)):
        for node in ast.walk(ast.parse(path.read_text())):
            modules = (
                [a.name for a in node.names]
                if isinstance(node, ast.Import)
                else [node.module or ""]
                if isinstance(node, ast.ImportFrom)
                else []
            )
            if any(m == "langgraph" or m.startswith("langgraph.") for m in modules):
                offenders.append(str(path.relative_to(client_dir(name))))
    assert not offenders, f"{name}: clients must not import langgraph: {offenders}"


def test_public_api(name: str) -> None:
    init = client_dir(name) / "__init__.py"
    tree = ast.parse(init.read_text())
    has_all = any(
        isinstance(node, ast.Assign)
        and any(getattr(t, "id", None) == "__all__" for t in node.targets)
        for node in tree.body
    )
    assert has_all, f"{name}: __init__.py must define __all__"
    module = module_of(name)
    missing = [n for n in module.__all__ if not hasattr(module, n)]
    assert not missing, f"{name}: __all__ lists names that don't exist: {missing}"


def test_one_client_class(name: str) -> None:
    classes = [c.__name__ for c in interface.client_classes(module_of(name))]
    assert len(classes) == 1, (
        f"{name}: must export exactly one class, the client, in __all__ (besides Pydantic models "
        f"and exceptions). Found: {classes}. Test stand-ins belong in the client's tests/ folder."
    )
    cls = client_class_of(name)
    assert class_name_matches(cls, name), (
        f"{name}: the client class must be named after its folder (e.g. `database` → `Database`, "
        f"`llm` → `LLM`), not {cls.__name__}"
    )


def test_exports_are_models_or_errors(name: str) -> None:
    """Besides the client class, __all__ holds only Pydantic models and exceptions."""
    module = module_of(name)
    classes = interface.client_classes(module)
    other = [
        export
        for export in module.__all__
        if (obj := getattr(module, export)) not in classes and not interface.is_model_or_error(obj)
    ]
    assert not other, (
        f"{name}: __all__ may hold only the client class, Pydantic models and exceptions. "
        f"Not allowed: {other}"
    )


def test_client_shape(name: str) -> None:
    cls = client_class_of(name)
    found = interface.problems(cls)
    assert not found, (
        f"{name}: {cls.__name__} doesn't have the standard shape (standards/docs/client.md): "
        + "; ".join(found)
    )


def test_readme_interface_current(name: str) -> None:
    cls = client_class_of(name)
    if interface.problems(cls):
        pytest.fail(f"{name}: fix the client class first; see test_client_shape")
    text = (client_dir(name) / "README.md").read_text()
    if interface.START not in text or interface.END not in text:
        pytest.fail(f"{name}: README.md Interface section needs the markers from the template")
    assert interface.update(text, cls, module_of(name)) == text, (
        f"{name}: README.md Interface section is out of date. Run: "
        "uv run python standards/conformance-tests/client_interface.py"
    )
