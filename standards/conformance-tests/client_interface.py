"""A client's interface, read from its code: check its shape, and generate its README section.

The interface is defined once, in the client's code: its one public class, that class's
constructor and public methods, and the models and errors it exports (see
``standards/docs/client.md``). This module:

- finds the client class (the one class in ``__all__`` that isn't a model or an error);
- checks its shape (``problems``);
- renders the README's Interface section from it (``render``), between two markers.

Write every client README: ``uv run python standards/conformance-tests/client_interface.py``.
The conformance tests use the same functions and fail when a README is out of date.
"""

from __future__ import annotations

import importlib
import importlib.util
import inspect
import pkgutil
import typing
from pathlib import Path
from types import ModuleType
from typing import Any

from pydantic import BaseModel

import workflow_lab.clients as clients_pkg

_spec = importlib.util.spec_from_file_location(
    "component_interface", Path(__file__).with_name("component_interface.py")
)
_component = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_component)
type_name = _component.type_name

START = "<!-- interface:start (generated: standards/conformance-tests/client_interface.py) -->"
END = "<!-- interface:end -->"
_MAX_LINE = 100


# --- finding and checking the client class ---------------------------------------------------


def is_model_or_error(obj: object) -> bool:
    return inspect.isclass(obj) and issubclass(obj, BaseModel | BaseException)


def client_classes(module: ModuleType) -> list[type]:
    """The classes in ``__all__`` that aren't models or errors (a conforming client has one)."""
    return [
        obj
        for name in getattr(module, "__all__", [])
        if inspect.isclass(obj := getattr(module, name, None)) and not is_model_or_error(obj)
    ]


def methods(cls: type) -> list[tuple[str, Any]]:
    """The public methods defined on ``cls``, in source order."""
    found = []
    for name, attr in vars(cls).items():
        if name.startswith("_"):
            continue
        fn = attr.__func__ if isinstance(attr, staticmethod | classmethod) else attr
        if inspect.isfunction(fn):
            found.append((name, fn))
    return found


def problems(cls: type) -> list[str]:
    """What's wrong with ``cls`` as a client; empty when it has the standard shape."""
    found: list[str] = []
    if not _own_doc(cls):
        found.append("the class needs a docstring")
    if "__init__" in vars(cls):
        found += [f"constructor: {p}" for p in _signature_problems(cls.__init__, docstring=False)]
    public = methods(cls)
    if not public:
        found.append("needs at least one public method")
    for name, fn in public:
        found += [f"{name}(): {p}" for p in _signature_problems(fn, docstring=True)]
    return found


def _signature_problems(fn: Any, *, docstring: bool) -> list[str]:
    found = []
    if docstring and not inspect.getdoc(fn):
        found.append("needs a docstring")
    try:
        hints = typing.get_type_hints(fn)
    except NameError as exc:
        return [*found, f"type hints can't be resolved: {exc}"]
    untyped = [
        p.name
        for p in _params(fn)
        if p.name not in hints and p.kind not in (p.VAR_POSITIONAL, p.VAR_KEYWORD)
    ]
    if untyped:
        found.append(f"parameters need types: {untyped}")
    if "return" not in hints:
        found.append("needs a return type")
    return found


# --- rendering the README section ------------------------------------------------------------


def render(cls: type, module: ModuleType) -> str:
    """The Interface section for client ``cls``: constructor, methods, models and errors."""
    lines = [f"class {cls.__name__}:"]
    lines.append(_def("__init__", cls.__init__) if "__init__" in vars(cls) else "    ...")
    lines += [_def(name, fn) for name, fn in methods(cls)]
    parts = ["```python", "\n".join(lines), "```", "", _own_doc(cls)]

    parts += ["", "| Method | Description |", "| --- | --- |"]
    for name, fn in methods(cls):
        parts.append(f"| `{name}()` | {_cell(' '.join(inspect.getdoc(fn).split()))} |")

    exported = [getattr(module, n) for n in module.__all__]
    for model in [m for m in exported if inspect.isclass(m) and issubclass(m, BaseModel)]:
        parts += ["", f"**`{model.__name__}`**", "", _component._fields_table(model)]
    errors = [e for e in exported if inspect.isclass(e) and issubclass(e, BaseException)]
    if errors:
        parts += ["", "| Error | Raised when |", "| --- | --- |"]
        for error in errors:
            parts.append(f"| `{error.__name__}` | {_cell(' '.join(_own_doc(error).split()))} |")
    return "\n".join(parts)


def update(readme: str, cls: type, module: ModuleType) -> str:
    """``readme`` with the text between the markers replaced by ``render(cls, module)``."""
    start, end = readme.find(START), readme.find(END)
    if start == -1 or end < start:
        raise ValueError(f"README has no Interface markers: {START} ... {END}")
    return f"{readme[: start + len(START)]}\n\n{render(cls, module)}\n\n{readme[end:]}"


def write_all() -> list[Path]:
    """Update the README of every conforming client; return the READMEs changed."""
    changed = []
    for info in pkgutil.iter_modules(clients_pkg.__path__):
        if not info.ispkg:
            continue
        module = importlib.import_module(f"{clients_pkg.__name__}.{info.name}")
        classes = client_classes(module)
        readme = Path(clients_pkg.__path__[0]) / info.name / "README.md"
        if len(classes) != 1 or problems(classes[0]) or not readme.is_file():
            continue  # not conforming yet: the conformance tests say why
        text = readme.read_text(encoding="utf-8")
        if START not in text:
            continue
        new = update(text, classes[0], module)
        if new != text:
            readme.write_text(new, encoding="utf-8")
            changed.append(readme)
    return changed


def _own_doc(cls: type) -> str:
    """The class's own docstring, not one inherited from a base class."""
    return inspect.cleandoc(cls.__doc__) if cls.__dict__.get("__doc__") else ""


def _params(fn: Any) -> list[inspect.Parameter]:
    """Parameters of ``fn`` without ``self`` or ``cls``."""
    params = list(inspect.signature(fn).parameters.values())
    return params[1:] if params and params[0].name in ("self", "cls") else params


def _def(name: str, fn: Any) -> str:
    """``fn`` as an indented stub line: ``def name(self, a: int) -> str: ...``."""
    hints = typing.get_type_hints(fn)
    prefix = "async def" if inspect.iscoroutinefunction(fn) else "def"
    first = list(inspect.signature(fn).parameters)[:1]
    parts = [p for p in first if p in ("self", "cls")]
    kw_only_started = False
    for p in _params(fn):
        if p.kind is p.KEYWORD_ONLY and not kw_only_started:
            parts.append("*")
            kw_only_started = True
        text = f"{p.name}: {type_name(hints[p.name])}" if p.name in hints else p.name
        if p.kind is p.VAR_POSITIONAL:
            text = f"*{text}"
            kw_only_started = True
        elif p.kind is p.VAR_KEYWORD:
            text = f"**{text}"
        if p.default is not p.empty:
            text = f"{text} = {_component.py_repr(p.default)}"
        parts.append(text)
    returns = type_name(hints["return"]) if "return" in hints else "None"
    line = f"    {prefix} {name}({', '.join(parts)}) -> {returns}: ..."
    if len(line) > _MAX_LINE:
        inner = "".join(f"        {p},\n" for p in parts)
        line = f"    {prefix} {name}(\n{inner}    ) -> {returns}: ..."
    return line


def _cell(text: str) -> str:
    """Escape pipes so a value like ``Path | None`` stays in its table cell."""
    return text.replace("|", "\\|")


if __name__ == "__main__":
    for path in write_all():
        print(f"Updated {path}")
