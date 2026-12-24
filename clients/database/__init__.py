"""Store and read Pydantic rows in a SQL database. See ``SPEC.md`` for the rules."""

from clients.database.database import (
    Database,
    RowMismatchError,
    SchemaMismatchError,
    UnknownTableError,
    UpsertResult,
)

__all__ = [
    "Database",
    "RowMismatchError",
    "SchemaMismatchError",
    "UnknownTableError",
    "UpsertResult",
]
