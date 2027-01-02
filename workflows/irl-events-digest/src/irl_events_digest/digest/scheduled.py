"""What ``--scheduled`` adds to a run that nobody watches, saves to the cloud and has public logs:
a check of the settings before anything paid, and output that holds nothing private."""

from __future__ import annotations

import logging
import warnings
from collections.abc import Iterator, Mapping
from contextlib import contextmanager

from ..context import DATABASE_URL_VAR, RECIPIENT_VAR, STORAGE_ROOT_VAR

REQUIRED = (
    "OPENROUTER_API_KEY",
    "BRIGHTDATA_API_KEY",
    "BRIGHTDATA_ZONE",
    STORAGE_ROOT_VAR,
    DATABASE_URL_VAR,
    "STORAGE_S3_ENDPOINT_URL",
    "STORAGE_S3_REGION",
    "STORAGE_S3_ACCESS_KEY_ID",
    "STORAGE_S3_SECRET_ACCESS_KEY",
)
EMAIL_REQUIRED = ("AGENTMAIL_API_KEY", "AGENTMAIL_INBOX", RECIPIENT_VAR)


def settings_problem(env: Mapping[str, str], send_email: bool) -> str:
    """Why a scheduled run can't start, naming the settings but never their values; empty if it
    can."""
    names = REQUIRED + (EMAIL_REQUIRED if send_email else ())
    missing = [name for name in names if not env.get(name, "").strip()]
    if missing:
        return f"Missing settings: {', '.join(missing)}"
    # What a runner writes to its own disk is lost when it ends.
    if not env[STORAGE_ROOT_VAR].startswith("s3://"):
        return f"{STORAGE_ROOT_VAR} must be an s3:// URL"
    if env[DATABASE_URL_VAR].startswith("sqlite"):
        return f"{DATABASE_URL_VAR} must be a database server, not SQLite"
    return ""


@contextmanager
def quiet_libraries() -> Iterator[None]:
    """Silence library logs and warnings, which can quote URLs, settings or page text."""
    logging.disable(logging.CRITICAL)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            yield
    finally:
        logging.disable(logging.NOTSET)


def describe(error: Exception) -> str:
    """The kind of error and the step it stopped. Its message and traceback are left out: they can
    quote the database URL or an event."""
    # LangGraph adds a note naming the node that raised.
    notes = getattr(error, "__notes__", [])
    steps = [note for note in notes if note.startswith("During task with name ")]
    return " ".join([type(error).__name__, *steps])
