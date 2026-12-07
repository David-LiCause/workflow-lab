"""Per-workflow dashboards: a small config of KPI cards and charts, keyed by graph id.

Adding a workflow's dashboard is a `DASHBOARDS` entry; a workflow without one shows only its
table browser. Aggregation runs in Python over the needed columns, which keeps it the same on
SQLite and Postgres; workflow tables are thousands of rows, not millions.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any, Literal

from sqlalchemy.engine import Connection

from workflow_lab.components.storage import Storage
from workflow_lab_api.contracts.workflows import (
    BarWidget,
    Dashboard,
    KpiWidget,
    MarkdownWidget,
    TableWidget,
    Widget,
)
from workflow_lab_api.workflows.database import UnknownTableError, select_columns

Where = Mapping[str, Any]  # column → required value (all must match)


@dataclass(frozen=True)
class Kpi:
    """A number: row count, or distinct count / sum of `column`."""

    title: str
    table: str
    agg: Literal["count", "distinct", "sum"] = "count"
    column: str | None = None
    where: Where = field(default_factory=dict)
    detail: str = ""


@dataclass(frozen=True)
class CountBy:
    """Bar chart of row counts per value of `column` (each list item, if `json_list`)."""

    title: str
    table: str
    column: str
    label: str = "Count"
    json_list: bool = False
    top: int = 12
    where: Where = field(default_factory=dict)


@dataclass(frozen=True)
class CountOverTime:
    """Stacked bar chart: rows per month of `date_column`, one series per `series_column`."""

    title: str
    table: str
    date_column: str
    series_column: str


@dataclass(frozen=True)
class Rows:
    """A short table: `columns` of the first `limit` rows by `order_by`, newest first."""

    title: str
    table: str
    columns: tuple[str, ...]
    order_by: str
    limit: int = 10


@dataclass(frozen=True)
class LatestFile:
    """The newest Markdown file in storage matching `pattern` (by YYYY-MM-DD in its name)."""

    title: str
    pattern: str


Spec = Kpi | CountBy | CountOverTime | Rows | LatestFile

DASHBOARDS: dict[str, list[Spec]] = {
    "healthtech_news_collect": [
        Kpi("Events", "events"),
        Kpi("Companies", "events", agg="distinct", column="company"),
        Kpi(
            "Funding raised (USD)",
            "events",
            agg="sum",
            column="amount_usd",
            where={"event_type": "funding"},
        ),
        Kpi("In review queue", "review_queue", detail="Rejected or low-confidence rows"),
        CountOverTime("Events by month", "events", "event_date", "event_type"),
        Rows(
            "Recent events",
            "events",
            ("event_date", "company", "event_type", "headline", "amount_usd"),
            order_by="event_date",
        ),
    ],
    "healthtech_discovery": [
        Kpi("Companies", "companies"),
        Kpi("Health tech", "companies", where={"archetype": "health_tech"}),
        Kpi("Unclassified", "companies", where={"archetype": "unclassified"}),
        Kpi("In review queue", "review_queue", detail="Rejected or low-confidence rows"),
        CountBy("Companies by archetype", "companies", "archetype", label="Companies"),
        CountBy(
            "Companies by source",
            "companies",
            "sources",
            label="Companies",
            json_list=True,
            top=15,
        ),
        Rows(
            "Newest companies",
            "companies",
            ("name", "archetype", "website", "sources", "first_seen"),
            order_by="first_seen",
        ),
    ],
    "health_ai_digest": [
        Kpi("Papers", "papers"),
        Kpi("Health AI papers", "papers", where={"is_health_ai": True}),
        Kpi("In review queue", "review_queue", detail="Rejected or low-confidence rows"),
        CountBy(
            "Health AI papers by clinical area",
            "papers",
            "clinical_area",
            label="Papers",
            where={"is_health_ai": True},
        ),
        LatestFile("Latest digest", "digests/digest_*.md"),
    ],
}


def _matches(row: Mapping[str, Any], where: Where) -> bool:
    return all(row.get(column) == value for column, value in where.items())


def _kpi(spec: Kpi, conn: Connection) -> KpiWidget:
    columns = sorted({*([spec.column] if spec.column else []), *spec.where})
    rows = [r for r in select_columns(conn, spec.table, columns) if _matches(r, spec.where)]
    if spec.agg == "count":
        value: float = len(rows)
    elif spec.agg == "distinct":
        value = len({r[spec.column] for r in rows if r[spec.column] is not None})
    else:
        value = sum(r[spec.column] or 0 for r in rows)
    return KpiWidget(title=spec.title, value=value, detail=spec.detail)


def _count_by(spec: CountBy, conn: Connection) -> BarWidget:
    rows = select_columns(conn, spec.table, sorted({spec.column, *spec.where}))
    counts: Counter[str] = Counter()
    for row in rows:
        if not _matches(row, spec.where):
            continue
        value = row[spec.column]
        values = (value or []) if spec.json_list else [value]
        counts.update(str(v) if v not in (None, "") else "(blank)" for v in values)
    data = [{"name": name, spec.label: n} for name, n in counts.most_common(spec.top)]
    return BarWidget(
        title=spec.title, index="name", categories=[spec.label], data=data, layout="vertical"
    )


def _count_over_time(spec: CountOverTime, conn: Connection) -> BarWidget:
    rows = select_columns(conn, spec.table, [spec.date_column, spec.series_column])
    by_month: dict[str, Counter[str]] = defaultdict(Counter)
    for row in rows:
        if row[spec.date_column] is None:
            continue
        by_month[str(row[spec.date_column])[:7]][str(row[spec.series_column])] += 1
    series = sorted({s for counts in by_month.values() for s in counts})
    data = [
        {"month": month, **{s: by_month[month].get(s, 0) for s in series}}
        for month in sorted(by_month)
    ]
    return BarWidget(title=spec.title, index="month", categories=series, data=data, stacked=True)


def _rows(spec: Rows, conn: Connection) -> TableWidget:
    rows = select_columns(conn, spec.table, list(dict.fromkeys([*spec.columns, spec.order_by])))
    rows.sort(key=lambda r: (r[spec.order_by] is not None, str(r[spec.order_by])), reverse=True)
    return TableWidget(
        title=spec.title,
        columns=list(spec.columns),
        rows=[{c: r[c] for c in spec.columns} for r in rows[: spec.limit]],
    )


def _latest_file(spec: LatestFile, storage: Storage) -> MarkdownWidget:
    path = storage.latest(spec.pattern)
    if path is None:
        return MarkdownWidget(title=spec.title, error=f"No file matching {spec.pattern} yet")
    return MarkdownWidget(title=spec.title, content=storage.read_text(path), source=path)


_EMPTY: dict[type, Callable[[Spec], Widget]] = {
    Kpi: lambda s: KpiWidget(title=s.title),
    CountBy: lambda s: BarWidget(title=s.title, index="name", categories=[s.label]),
    CountOverTime: lambda s: BarWidget(title=s.title, index="month", categories=[]),
    Rows: lambda s: TableWidget(title=s.title, columns=list(s.columns)),
    LatestFile: lambda s: MarkdownWidget(title=s.title),
}


def build_dashboard(
    workflow_id: str,
    conn: Connection | None,
    storage: Storage | None,
    specs: list[Spec] | None = None,
) -> Dashboard:
    """Compute every widget; one that can't be computed carries an `error` instead of data."""
    specs = DASHBOARDS.get(workflow_id, []) if specs is None else specs
    widgets: list[Widget] = []
    for spec in specs:
        try:
            if isinstance(spec, LatestFile):
                if storage is None:
                    raise FileNotFoundError("Storage isn't available")
                widget: Widget = _latest_file(spec, storage)
            elif conn is None:
                raise UnknownTableError("No database yet: run the workflow first")
            elif isinstance(spec, Kpi):
                widget = _kpi(spec, conn)
            elif isinstance(spec, CountBy):
                widget = _count_by(spec, conn)
            elif isinstance(spec, CountOverTime):
                widget = _count_over_time(spec, conn)
            else:
                widget = _rows(spec, conn)
        except (UnknownTableError, FileNotFoundError) as exc:
            widget = _EMPTY[type(spec)](spec).model_copy(update={"error": _message(exc)})
        widgets.append(widget)
    return Dashboard(workflow_id=workflow_id, widgets=widgets)


def _message(exc: Exception) -> str:
    text = str(exc.args[0]) if exc.args else str(exc)
    if isinstance(exc, UnknownTableError) and " " not in text:
        return f"Table {text!r} not found: run the workflow first"
    return text
