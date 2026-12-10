"""Read the component catalog from `workflow_lab.components`.

Each component is a subpackage. Its summary and extra come from its `README.md`, its rules from
`SPEC.md`, and its signatures from the names it exports (`__all__`), read with `inspect`.
"""

import importlib
import inspect
import logging
import pkgutil
import re
from pathlib import Path
from typing import ForwardRef

import workflow_lab.components as components_pkg
from workflow_lab_api.contracts.components import ComponentDetail, ComponentSummary, Signature

log = logging.getLogger(__name__)

_EXTRA = re.compile(r"uv sync --extra (\w+)")
_HEADER = re.compile(r"\A---\n.*?\n---\n", re.DOTALL)


def component_names() -> list[str]:
    """Subpackages of `workflow_lab.components`, sorted."""
    return sorted(m.name for m in pkgutil.iter_modules(components_pkg.__path__) if m.ispkg)


def list_components() -> list[ComponentSummary]:
    return [_summary(name, _read(name, "README.md")) for name in component_names()]


def get_component(name: str) -> ComponentDetail | None:
    """The component's detail, or None if there's no component with that name."""
    if name not in component_names():
        return None
    readme = without_header(_read(name, "README.md"))
    return ComponentDetail(
        **_summary(name, readme).model_dump(),
        readme=readme,
        spec=_read(name, "SPEC.md"),
        signatures=signatures(name),
    )


def signatures(name: str) -> list[Signature]:
    """Public signatures: exported functions, and exported classes with their public methods.

    Exceptions are skipped. A component whose dependencies (its extra) aren't installed can't be
    imported, so it has no signatures.
    """
    try:
        module = importlib.import_module(f"{components_pkg.__name__}.{name}")
    except ImportError as exc:
        log.warning("Can't import component %s: %s", name, exc)
        return []
    result: list[Signature] = []
    for export in getattr(module, "__all__", []):
        obj = getattr(module, export)
        if inspect.isclass(obj):
            if issubclass(obj, BaseException):
                continue
            result.append(_signature(export, obj, _own_doc(obj)))
            for attr, member in vars(obj).items():
                if not attr.startswith("_") and inspect.isfunction(member):
                    result.append(
                        _signature(f"{export}.{attr}", member, member.__doc__, method=True)
                    )
        elif inspect.isfunction(obj):
            result.append(_signature(export, obj, obj.__doc__))
    return result


def without_header(readme: str) -> str:
    """The README without its leading `---` header block, if it has one."""
    return _HEADER.sub("", readme, count=1).lstrip()


def summary_line(readme: str) -> str:
    """First sentence of the README's first paragraph after its title (and its `---` header)."""
    readme = without_header(readme)
    for block in re.split(r"\n\s*\n", readme):
        text = " ".join(line.strip() for line in block.splitlines())
        if text and not text.startswith("#"):
            match = re.match(r"(.+?\.)(\s|$)", text)
            return match.group(1) if match else text
    return ""


def extra_name(readme: str) -> str | None:
    """The optional extra the README says to install (`uv sync --extra <name>`)."""
    match = _EXTRA.search(readme)
    return match.group(1) if match else None


def _summary(name: str, readme: str) -> ComponentSummary:
    return ComponentSummary(name=name, summary=summary_line(readme), extra=extra_name(readme))


def _read(name: str, filename: str) -> str:
    """A file from the component's folder, or "" if it doesn't exist."""
    for root in components_pkg.__path__:
        path = Path(root) / name / filename
        if path.is_file():
            return path.read_text(encoding="utf-8")
    return ""


def _own_doc(cls: type) -> str | None:
    """The class's own docstring: not one inherited from a base class (e.g. Pydantic's), and not
    the `Name(field, ...)` one that dataclasses and NamedTuples generate."""
    doc = cls.__dict__.get("__doc__")
    return None if doc and doc.startswith(f"{cls.__name__}(") else doc


class _Raw(str):
    """An annotation written as text; printed as-is instead of quoted."""

    def __repr__(self) -> str:
        return str(self)


def _plain(annotation: object) -> object:
    """String and forward-ref annotations (`from __future__ import annotations`) as bare text."""
    if isinstance(annotation, str):
        return _Raw(annotation)
    if isinstance(annotation, ForwardRef):
        return _Raw(annotation.__forward_arg__)
    return annotation


def _signature(name: str, obj: object, doc: str | None, *, method: bool = False) -> Signature:
    if inspect.isclass(obj) and getattr(obj, "_is_protocol", False):
        text = "Protocol"
    else:
        try:
            sig = inspect.signature(obj)
        except (TypeError, ValueError):
            text = "(...)"
        else:
            params = [p.replace(annotation=_plain(p.annotation)) for p in sig.parameters.values()]
            if method and params and params[0].name in ("self", "cls"):
                params = params[1:]
            sig = sig.replace(parameters=params, return_annotation=_plain(sig.return_annotation))
            text = str(sig)
            if inspect.iscoroutinefunction(obj):
                text = f"async {text}"
    return Signature(name=name, signature=text, doc=inspect.cleandoc(doc) if doc else "")
