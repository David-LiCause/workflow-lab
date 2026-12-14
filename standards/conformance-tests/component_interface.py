"""A component's interface, read from its code: check its shape, and generate its README section.

The interface is defined once, in the component's code: its one public function and that
function's input and output models (see ``standards/docs/component.md``). This module:

- finds the entry point (the one function in ``__all__``) and checks its shape (``problems``);
- renders the README's Interface section from it (``render``), between two markers.

Write every component README: ``uv run python standards/conformance-tests/component_interface.py``.
The conformance tests use the same functions and fail when a README is out of date.
"""

from __future__ import annotations

import importlib
import inspect
import pkgutil
import types
import typing
from pathlib import Path
from types import ModuleType
from typing import Annotated, Any, Literal, TypeVar, Union, get_args, get_origin

import annotated_types
from pydantic import BaseModel
from pydantic.fields import FieldInfo

import workflow_lab.components as components_pkg
from workflow_lab.metrics import Result

START = "<!-- interface:start (generated: standards/conformance-tests/component_interface.py) -->"
END = "<!-- interface:end -->"
_MAX_LINE = 100


# --- finding and checking the entry point ----------------------------------------------------


def entry_points(module: ModuleType) -> list[Any]:
    """The functions the component exports in ``__all__`` (a conforming one has exactly one)."""
    return [
        obj
        for name in getattr(module, "__all__", [])
        if inspect.isfunction(obj := getattr(module, name, None))
    ]


def input_model(fn: Any) -> type[BaseModel] | None:
    """The type of the first parameter, if it is a Pydantic model."""
    params = list(inspect.signature(fn).parameters.values())
    tp = typing.get_type_hints(fn).get(params[0].name) if params else None
    return tp if _is_model(tp) else None


def output_model(fn: Any) -> type[BaseModel] | None:
    """X for a return type of ``Result[X]``, if X is a Pydantic model."""
    meta = getattr(typing.get_type_hints(fn).get("return"), "__pydantic_generic_metadata__", None)
    if not meta or meta["origin"] is not Result or len(meta["args"]) != 1:
        return None
    tp = meta["args"][0]
    return tp if _is_model(tp) else None


def problems(fn: Any) -> list[str]:
    """What's wrong with ``fn`` as an entry point; empty when it has the standard shape."""
    found: list[str] = []
    if inspect.iscoroutinefunction(fn):
        found.append("must be a sync function")
    if not inspect.getdoc(fn):
        found.append("needs a docstring")
    try:
        hints = typing.get_type_hints(fn)
    except NameError as exc:
        return [*found, f"type hints can't be resolved: {exc}"]

    params = list(inspect.signature(fn).parameters.values())
    positional = (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
    if not params or params[0].kind not in positional or input_model(fn) is None:
        found.append("the first parameter must be the input, typed as a Pydantic model")
    rest = params[1:]
    not_keyword_only = [p.name for p in rest if p.kind is not inspect.Parameter.KEYWORD_ONLY]
    if not_keyword_only:
        found.append(f"parameters after the input must be keyword-only: {not_keyword_only}")
    untyped = [p.name for p in rest if p.name not in hints]
    if untyped:
        found.append(f"keyword-only parameters need types: {untyped}")
    if output_model(fn) is None:
        found.append("must return Result[<Output model>] from workflow_lab.metrics")

    for role, model in (("input", input_model(fn)), ("output", output_model(fn))):
        if model is None:
            continue
        undescribed = [
            name
            for name, info in model.model_fields.items()
            if not (info.description and info.description.strip())
        ]
        if undescribed:
            found.append(f"{role} model fields need a description: {', '.join(undescribed)}")
        try:
            model.model_json_schema()
        except Exception as exc:  # noqa: BLE001 - any failure means it isn't plain data
            reason = str(exc).splitlines()[0]
            found.append(
                f"{role} model {model.__name__} must be plain data with a JSON schema; pass "
                f"clients and other objects as keyword-only parameters ({reason})"
            )
    return found


# --- rendering the README section ------------------------------------------------------------


def render(fn: Any) -> str:
    """The Interface section for entry point ``fn``: signature, docstring, input and output."""
    hints = typing.get_type_hints(fn)
    params = list(inspect.signature(fn).parameters.values())
    parts = [_param(params[0], hints)]
    if len(params) > 1:
        parts += ["*", *(_param(p, hints) for p in params[1:])]
    returns = type_name(hints["return"])
    line = f"def {fn.__name__}({', '.join(parts)}) -> {returns}"
    if len(line) > _MAX_LINE:
        line = f"def {fn.__name__}(\n" + "".join(f"    {p},\n" for p in parts) + f") -> {returns}"
    inp, out = input_model(fn), output_model(fn)
    return "\n".join(
        [
            "```python",
            line,
            "```",
            "",
            inspect.getdoc(fn) or "",
            "",
            f"**Input:** `{type_name(inp)}`",
            "",
            _fields_table(inp),
            "",
            f"**Output:** `{type_name(out)}`, in `Result.output`, next to the standard "
            "`Result.metrics`",
            "",
            _fields_table(out),
        ]
    )


def update(readme: str, fn: Any) -> str:
    """``readme`` with the text between the markers replaced by ``render(fn)``."""
    start, end = readme.find(START), readme.find(END)
    if start == -1 or end < start:
        raise ValueError(f"README has no Interface markers: {START} ... {END}")
    return f"{readme[: start + len(START)]}\n\n{render(fn)}\n\n{readme[end:]}"


def type_name(tp: Any) -> str:
    """A type as you would write it: ``Path | None``, ``list[ExtractedRow[T]]``."""
    if tp is type(None):
        return "None"
    if tp is Any:
        return "Any"
    if isinstance(tp, TypeVar):
        return tp.__name__
    origin, args = get_origin(tp), get_args(tp)
    if origin is Annotated:
        return type_name(args[0])
    if origin in (Union, types.UnionType):
        return " | ".join(type_name(a) for a in args)
    if origin is Literal:
        return f"Literal[{', '.join(repr(a) for a in args)}]"
    if origin is not None:
        name = getattr(origin, "__name__", str(origin))
        return f"{name}[{', '.join(type_name(a) for a in args)}]" if args else name
    meta = getattr(tp, "__pydantic_generic_metadata__", None)
    if meta and meta["origin"] is not None:
        return f"{meta['origin'].__name__}[{', '.join(type_name(a) for a in meta['args'])}]"
    if isinstance(tp, type):
        return tp.__name__
    return str(tp).replace("typing.", "")


def write_all() -> list[Path]:
    """Update the README of every conforming component; return the READMEs changed."""
    changed = []
    for info in pkgutil.iter_modules(components_pkg.__path__):
        if not info.ispkg:
            continue
        functions = entry_points(importlib.import_module(f"{components_pkg.__name__}.{info.name}"))
        readme = Path(components_pkg.__path__[0]) / info.name / "README.md"
        if len(functions) != 1 or problems(functions[0]) or not readme.is_file():
            continue  # not conforming yet: the conformance tests say why
        text = readme.read_text(encoding="utf-8")
        if START not in text:
            continue
        new = update(text, functions[0])
        if new != text:
            readme.write_text(new, encoding="utf-8")
            changed.append(readme)
    return changed


def _is_model(tp: object) -> bool:
    return isinstance(tp, type) and issubclass(tp, BaseModel)


def _param(param: inspect.Parameter, hints: dict[str, Any]) -> str:
    text = f"{param.name}: {type_name(hints[param.name])}"
    if param.default is inspect.Parameter.empty:
        return text
    return f"{text} = {py_repr(param.default)}"


def py_repr(value: Any) -> str:
    """``repr`` with strings in double quotes, as ruff formats Python code."""
    if isinstance(value, str) and '"' not in value:
        return '"' + repr(value)[1:-1].replace("\\'", "'") + '"'
    return repr(value)


def _fields_table(model: type[BaseModel] | None) -> str:
    if model is None:
        return ""
    rows = ["| Field | Type | Default | Description |", "| --- | --- | --- | --- |"]
    for name, info in model.model_fields.items():
        kind = f"`{type_name(info.annotation)}`{_constraints(info)}"
        description = " ".join((info.description or "").split())
        cells = [f"`{name}`", kind, _default(info), description]
        rows.append("| " + " | ".join(_cell(c) for c in cells) + " |")
    return "\n".join(rows)


def _default(info: FieldInfo) -> str:
    if info.is_required():
        return "required"
    if info.default_factory is not None:
        return f"`{getattr(info.default_factory, '__name__', 'factory')}()`"
    return f"`{info.default!r}`"


_BOUNDS = {
    annotated_types.Ge: ("ge", ">="),
    annotated_types.Gt: ("gt", ">"),
    annotated_types.Le: ("le", "<="),
    annotated_types.Lt: ("lt", "<"),
    annotated_types.MinLen: ("min_length", "min length"),
    annotated_types.MaxLen: ("max_length", "max length"),
}


def _constraints(info: FieldInfo) -> str:
    found = [
        f"{label} {getattr(item, attr)}"
        for item in info.metadata
        for kind, (attr, label) in _BOUNDS.items()
        if isinstance(item, kind)
    ]
    return f" ({', '.join(found)})" if found else ""


def _cell(text: str) -> str:
    """Escape pipes so a value like ``Path | None`` stays in its table cell."""
    return text.replace("|", "\\|")


if __name__ == "__main__":
    for path in write_all():
        print(f"Updated {path}")
