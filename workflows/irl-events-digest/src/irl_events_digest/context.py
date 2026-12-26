"""Runtime context: the workflow's inputs. See ``README.md``.

Plain, JSON-serializable settings only, so LangGraph Studio can show and edit them. Clients are
built from them once per run, as cached properties; nodes reach them through ``runtime.context``.
"""

from __future__ import annotations

import os
from datetime import date, datetime
from functools import cached_property
from zoneinfo import ZoneInfo

from langgraph.runtime import Runtime
from pydantic import BaseModel, Field

from clients.database import Database
from clients.llm import LLM
from clients.llm.llm import DEFAULT_MODEL
from clients.storage import Storage

PROJECT = "irl-events-digest"
STORAGE_ROOT_VAR = "IRL_EVENTS_DIGEST_STORAGE_ROOT"
DATABASE_URL_VAR = "IRL_EVENTS_DIGEST_DATABASE_URL"
RECIPIENT_VAR = "IRL_EVENTS_DIGEST_RECIPIENT"
DEFAULT_STORAGE_ROOT = f"data/storage/{PROJECT}"
DEFAULT_DATABASE_URL = f"sqlite:///data/db/{PROJECT}/events.db"
EASTERN = ZoneInfo("America/New_York")  # "today" and every event time


def today_eastern() -> date:
    return datetime.now(EASTERN).date()


class Context(BaseModel):
    storage_root: str = Field(
        default_factory=lambda: os.environ.get(STORAGE_ROOT_VAR) or DEFAULT_STORAGE_ROOT,
        description=f"Local path or bucket URL for saved pages and the extraction cache. "
        f"Default: ${STORAGE_ROOT_VAR}, else {DEFAULT_STORAGE_ROOT}.",
    )
    database_url: str = Field(
        default_factory=lambda: os.environ.get(DATABASE_URL_VAR) or DEFAULT_DATABASE_URL,
        description=f"SQLAlchemy URL for the events and review_queue tables. "
        f"Default: ${DATABASE_URL_VAR}, else {DEFAULT_DATABASE_URL}.",
    )
    model: str = Field(DEFAULT_MODEL, description="Claude model used for extraction")
    run_date: date = Field(
        default_factory=today_eastern,
        description="First day of the 7-day window. Default: today in America/New_York.",
    )
    use_unlocker: bool = Field(
        False,
        description="Fall back to Bright Data when a page is blocked (paid; off by default). "
        "Never used for sources that refuse automated requests.",
    )
    send_email: bool = Field(
        True,
        description=f"Email the digest to ${RECIPIENT_VAR}; skipped when that is not set. "
        "Either way it is saved.",
    )

    @property
    def recipient(self) -> str:
        """The one address the digest goes to. Read from the environment, not a field, so it is
        never stored with a run's settings."""
        return os.environ.get(RECIPIENT_VAR, "").strip()

    @cached_property
    def storage(self) -> Storage:
        return Storage(self.storage_root)

    @cached_property
    def database(self) -> Database:
        return Database(self.database_url)

    @cached_property
    def llm(self) -> LLM:
        return LLM(self.model)


def get_context(runtime: Runtime[Context]) -> Context:
    """``runtime.context``, or all defaults when the caller passed none (e.g. a Studio run)."""
    return runtime.context or Context()
