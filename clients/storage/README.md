---
requires_integration_tests: true  # talks to an API, website or database
---

# storage

## Description

Read, write and list files through one interface, rooted at a local path or an `s3://` URL, such
as a bucket in Supabase Storage. Switching is a config change. Rules are in [SPEC.md](SPEC.md).

## Use cases

- Keep a run's raw inputs, such as fetched pages and API responses, so a run can be replayed or
  debugged.
- Write outputs such as Markdown reports and digests, and list or load the latest one.
- Start in a local folder and move to S3 or Supabase Storage by changing only the root URL.

<!-- interface:start (generated: standards/conformance-tests/client_interface.py) -->

## Class

```python
Storage(root)
```

### Parameters

| Name | Type | Default | Description |
| --- | --- | --- | --- |
| `root` | text or path | required | The folder files are kept in: a local path or a URL such as `s3://bucket/folder`. An `s3://` root is reached with the `STORAGE_S3_*` env vars. |

### Methods

| Method | What it does | Takes | Returns |
| --- | --- | --- | --- |
| `read_bytes` | Read a file's bytes. Raises FileNotFoundError if it is missing. | `path` | bytes |
| `read_text` | Read a UTF-8 text file. Raises FileNotFoundError if it is missing. | `path` | text |
| `write_bytes` | Write bytes, creating parent folders and overwriting any existing file. | `path`, `data` | nothing |
| `write_text` | Write UTF-8 text, creating parent folders and overwriting any existing file. | `path`, `text` | nothing |
| `exists` | Check whether a file exists. False for a folder. | `path` | true/false |
| `list` | List the files matching a glob pattern, sorted, as paths relative to the root. | `pattern` (optional) | list of text |
| `latest` | Find the file with the newest date (YYYY-MM-DD) in its name. None if no file matches. | `pattern` | text or none |

<!-- interface:end -->

## Example

```python
from clients.storage import Storage

store = Storage("data")  # or Storage("s3://my-bucket/health-tech")
store.write_text("snapshots/vc/a16z_2026-11-20.md", "# a16z portfolio\n...")

store.list("snapshots/vc/*.md")  # ["snapshots/vc/a16z_2026-11-20.md"]
path = store.latest("research/incumbents_*.md")
report = store.read_text(path) if path else ""
```

For an `s3://` root, set these first, in `.env` for example. For Supabase Storage, take them from
its [S3 settings](https://supabase.com/docs/guides/storage/s3/authentication), and create the
bucket there too.

| Env var | What it is |
| --- | --- |
| `STORAGE_S3_ENDPOINT_URL` | The service's S3 address, e.g. `https://<project-ref>.storage.supabase.co/storage/v1/s3` |
| `STORAGE_S3_REGION` | The project's or bucket's region |
| `STORAGE_S3_ACCESS_KEY_ID` | An S3 access key |
| `STORAGE_S3_SECRET_ACCESS_KEY` | Its secret |

## Integration tests

- **Works with a real bucket:** writes, lists and reads back a text file and a binary file in a new
  folder of `TEST_STORAGE_ROOT`, then deletes them. Passes when both come back unchanged and are
  listed as soon as they're written.

## Limitations

- `s3://` roots are tested against Supabase Storage only, not AWS. Google Cloud Storage needs a
  package and credentials you add yourself, and isn't tested.
- `s3://` roots read only the `STORAGE_S3_*` env vars, not AWS credentials such as
  `AWS_ACCESS_KEY_ID` or `~/.aws`.
- Supabase refuses some characters in file names, including accented letters, `[`, `%`, `#` and
  `?`. Using one raises `OSError`.
- The bucket must already exist: it's never created. Writing to or listing a missing one raises
  `FileNotFoundError`.
- Writing replaces an existing file without a warning.
- `latest` goes by the date in the file's name, not when it was saved, and skips files with no date.
- Files can't be deleted.
