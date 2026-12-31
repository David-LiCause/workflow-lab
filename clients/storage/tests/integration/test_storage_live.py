"""Integration test for storage, against a real S3-compatible service such as Supabase Storage.

Run: `make integration-test name=storage`. Needs TEST_STORAGE_ROOT (an `s3://bucket` or
`s3://bucket/folder` in a bucket that already exists) and the STORAGE_S3_* variables in .env.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable, Iterator

import pytest

from clients.storage import Storage

pytestmark = pytest.mark.integration

TEXT_FILE = "reports/note_2026-01-02.md"
BINARY_FILE = "raw/data.bin"


@pytest.fixture
def store(require_env: Callable[..., dict[str, str]]) -> Iterator[Storage]:
    """Storage in a folder of its own, emptied afterwards."""
    env = require_env(
        "TEST_STORAGE_ROOT",
        "STORAGE_S3_ENDPOINT_URL",
        "STORAGE_S3_REGION",
        "STORAGE_S3_ACCESS_KEY_ID",
        "STORAGE_S3_SECRET_ACCESS_KEY",
    )
    root = env["TEST_STORAGE_ROOT"].rstrip("/")
    assert root.startswith("s3://"), "TEST_STORAGE_ROOT must be an s3:// URL"
    store = Storage(f"{root}/it-{uuid.uuid4().hex}")
    try:
        yield store
    finally:
        # Storage has no delete, so go through s3fs.
        for path in (TEXT_FILE, BINARY_FILE):
            if store.exists(path):
                store._fs.rm_file(store._full(path))
        assert store.list() == [], "the test's files weren't deleted"


def test_written_files_are_listed_and_read_back_unchanged(store: Storage) -> None:
    text = "Café — 健康 🩺\nline2\r\nline3"
    data = bytes(range(256))
    assert store.list() == []  # listed before writing, so a cached listing would show up below

    store.write_text(TEXT_FILE, text)
    store.write_bytes(BINARY_FILE, data)

    assert store.exists(TEXT_FILE) and store.exists(BINARY_FILE)
    assert not store.exists("reports") and not store.exists("reports/missing.md")
    assert store.list() == [BINARY_FILE, TEXT_FILE]
    assert store.list("reports/*.md") == [TEXT_FILE]
    assert store.latest("reports/*.md") == TEXT_FILE
    assert store.read_text(TEXT_FILE) == text
    assert store.read_bytes(BINARY_FILE) == data
    with pytest.raises(FileNotFoundError):
        store.read_bytes("reports/missing.md")
