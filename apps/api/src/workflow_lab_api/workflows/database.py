"""Read-only access to a workflow's database: list tables, page through rows, search.

SQLite files open in read-only mode (`mode=ro`); Postgres sessions are read-only
(`default_transaction_read_only`). A missing SQLite file means the workflow hasn't run yet: it
has no tables.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from functools import cache
from pathlib import Path
from typing import Any

import sqlalchemy as sa
from sqlalchemy.engine import Connection, Engine

from workflow_lab.clients.database.database import normalize_url
from workflow_lab_api.contracts.workflows import ColumnInfo, TableInfo


class UnknownTableError(LookupError):
    pass


class UnsupportedDatabaseError(ValueError):
    pass


def readonly_engine(url: str) -> Engine | None:
    """Engine that can't write, or None if a SQLite file doesn't exist yet (checked each call,
    so a workflow's first run shows up without a restart)."""
    parsed = sa.make_url(normalize_url(url))
    if parsed.get_backend_name() == "sqlite":
        path = parsed.database
        if not path or path == ":memory:" or not Path(path).is_file():
            return None
    return _engine(url)


@cache
def _engine(url: str) -> Engine:
    parsed = sa.make_url(normalize_url(url))
    backend = parsed.get_backend_name()
    if backend == "sqlite":
        uri = Path(parsed.database or "").resolve().as_uri() + "?mode=ro"
        return sa.create_engine(
            "sqlite://", creator=lambda: sqlite3.connect(uri, uri=True, check_same_thread=False)
        )
    if backend == "postgresql":
        return sa.create_engine(
            parsed, connect_args={"options": "-c default_transaction_read_only=on"}
        )
    raise UnsupportedDatabaseError(f"Read-only access isn't set up for {backend!r} databases")


@contextmanager
def connect(url: str) -> Iterator[Connection | None]:
    engine = readonly_engine(url)
    if engine is None:
        yield None
        return
    with engine.connect() as conn:
        yield conn


def table_names(conn: Connection) -> list[str]:
    return sorted(sa.inspect(conn).get_table_names())


def reflect(conn: Connection, table: str) -> sa.Table:
    if table not in table_names(conn):
        raise UnknownTableError(table)
    return sa.Table(table, sa.MetaData(), autoload_with=conn)


def columns_of(table: sa.Table) -> list[ColumnInfo]:
    return [ColumnInfo(name=c.name, type=str(c.type)) for c in table.columns]


def list_tables(conn: Connection | None) -> list[TableInfo]:
    if conn is None:
        return []
    tables = []
    for name in table_names(conn):
        table = reflect(conn, name)
        count = conn.execute(sa.select(sa.func.count()).select_from(table)).scalar_one()
        tables.append(TableInfo(name=name, row_count=count, columns=columns_of(table)))
    return tables


def _search_clause(table: sa.Table, search: str | None) -> sa.ColumnElement[bool] | None:
    if not search:
        return None
    escaped = search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    pattern = f"%{escaped}%"
    return sa.or_(*(sa.cast(c, sa.String).ilike(pattern, escape="\\") for c in table.columns))


def page_rows(
    conn: Connection, table_name: str, page: int, page_size: int, search: str | None
) -> tuple[sa.Table, list[dict[str, Any]], int]:
    """One page of rows (ordered by primary key) matching `search` in any column, and the total."""
    table = reflect(conn, table_name)
    where = _search_clause(table, search)
    count_query = sa.select(sa.func.count()).select_from(table)
    query = sa.select(table)
    if where is not None:
        count_query = count_query.where(where)
        query = query.where(where)
    order = list(table.primary_key.columns) or list(table.columns)[:1]
    query = query.order_by(*order).limit(page_size).offset((page - 1) * page_size)
    total = conn.execute(count_query).scalar_one()
    rows = [dict(row) for row in conn.execute(query).mappings()]
    return table, rows, total


def select_columns(conn: Connection, table_name: str, columns: list[str]) -> list[dict[str, Any]]:
    """All rows of the given columns (dashboards aggregate these in Python)."""
    table = reflect(conn, table_name)
    missing = [c for c in columns if c not in table.columns]
    if missing:
        raise UnknownTableError(f"{table_name} has no column(s) {', '.join(missing)}")
    if columns:
        query = sa.select(*(table.columns[c] for c in columns))
    else:  # just the row count matters: one empty dict per row
        query = sa.select(sa.literal(1).label("_")).select_from(table)
        return [{} for _ in conn.execute(query)]
    return [dict(row) for row in conn.execute(query).mappings()]
