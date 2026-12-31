---
requires_integration_tests: true  # talks to an API, website or database
requires_evals: true  # an AI model produces the output
---

# irl-events-digest: working notes

Details for running and changing this workflow. Start with [`README.md`](README.md).

## Run

```bash
uv run python -m irl_events_digest.digest             # from the workspace root: save and email
uv run python -m irl_events_digest.digest --no-send   # save only
```

Needs the local browser (`uv run crawl4ai-setup`, once) and `OPENROUTER_API_KEY`. `use_unlocker`
is on by default and also needs the Bright Data settings in
[`web_scraper`](../../components/web_scraper/AGENTS.md#dependencies). Without them, the calendars
that need Bright Data are listed as unread.

To email the digest, set these in `.env`:

- `IRL_EVENTS_DIGEST_RECIPIENT`: the one address it goes to. Left blank, nothing is sent.
- `AGENTMAIL_API_KEY` and `AGENTMAIL_INBOX` (the sending address): see
  [`email_sender`](../../components/email_sender/AGENTS.md#dependencies). AgentMail's free plan
  allows 100 emails a day and 3,000 a month, and adds a "Sent via AgentMail" footer to the digest.

Runs from LangGraph Studio send too, unless `send_email` is turned off.

To change a setting, set it in LangGraph Studio, or pass `Context(...)` to `graph.invoke`; the
command above uses the defaults, apart from `--no-send`.

### Scheduled runs

For runs that nobody watches, such as a daily one in GitHub Actions, whose logs are public:

```bash
uv run python -m irl_events_digest.digest --scheduled   # --no-send works with it too
```

It runs only when all of these are set, and names any that are missing:

- `OPENROUTER_API_KEY`, `BRIGHTDATA_API_KEY`, `BRIGHTDATA_ZONE`
- `IRL_EVENTS_DIGEST_STORAGE_ROOT`: an `s3://` URL, for example a folder in a Supabase bucket
- `IRL_EVENTS_DIGEST_DATABASE_URL`: a database server, not SQLite
- `STORAGE_S3_ENDPOINT_URL`, `STORAGE_S3_REGION`, `STORAGE_S3_ACCESS_KEY_ID`,
  `STORAGE_S3_SECRET_ACCESS_KEY`: see [`storage`](../../clients/storage/README.md#example)
- Unless `--no-send` is used: `AGENTMAIL_API_KEY`, `AGENTMAIL_INBOX`,
  `IRL_EVENTS_DIGEST_RECIPIENT`

It exits with 1 if it can't start, crashes, or doesn't send the email (unless `--no-send`). Unread
calendars alone don't fail it. The log leaves out why a calendar wasn't read, which the email and
the saved digest say, and shows a crash as the error's type and the node, without its message.

**Supabase setup, once:**

1. Apply the migrations: `supabase --workdir infrastructure db push`. This creates the
   `irl_events_digest` schema, which the API doesn't expose, and the `irl_events_digest_writer`
   login, limited to it. The first run creates the tables.
2. Give the login a password in the SQL editor:
   `alter role irl_events_digest_writer with password '<password>';`
3. Set the database URL, using the session pooler:
   `postgresql+psycopg://irl_events_digest_writer.<project-ref>:<password>@<pooler-host>:5432/postgres?sslmode=require`

## Reruns

- **Every run with sending on emails the digest**, including a rerun on the same day.
- A rerun on the same day reuses the saved pages and cached extractions. To fetch a source again,
  delete its file in `data/storage/irl-events-digest/pages/`. To extract again without fetching,
  delete `data/storage/irl-events-digest/cache/extract/`.
- With an `s3://` storage root, extractions aren't cached: a rerun reuses the pages but pays for
  the model again.
- The digest is saved as `data/storage/irl-events-digest/digests/digest_<run_date>.html` and `.txt`.

## Notes

- The calendars are listed in `digest/sources.py`; each becomes a `scrape_<name>` node, which
  saves the page, and an `extract_<name>` node, which reads it. Only file paths and URLs pass
  between them.
- LangGraph runs the graph in steps, so extraction starts only once every calendar is scraped.
- Blocked sites, as of 2026-12-31: Harvard Book Store (Cloudflare challenge) and MIT Museum (429)
  block the local browser and are read through Bright Data. Harvard FAS Science is unread: its
  events page is gone (before that, Akamai blocked every page tried). It stays in the list.
- Harvard Book Store is unreliable through Bright Data: on 2026-12-31, 4 of 15 page requests failed
  (2 timed out, 2 hit the bot protection), and successful ones often took 35-60 s. Fetches wait up
  to 120 s. A failed page isn't retried until the next run, so its live test can fail.
- Harvard Book Store shows one month at a time (`/events/<year>/<month>`). A window that runs into
  the next month reads both pages, and the calendar is unread if either fails.
- Cost: a full run was about $0.04 on 2026-12-31, mostly the model. Bright Data is $0.0015 a
  request, for the pages the local browser can't read.
- `robots.txt`: Harvard Book Store disallows AI crawlers and agents, and Harvard SEAS disallows the
  filtered calendar URL used here. Check the terms of use before relying on either. The owner chose
  to read Harvard Book Store anyway (issue #75).
- In the `events` table, a title or time changed by the site, or read differently on a later day,
  adds a second row. Events are never removed, including cancelled ones.
- Rows that failed validation or had low confidence go to `review_queue`, not `events`.

### Evals

- `evals/calendars.py` holds the 10 calendars: page URL, "today" and the events to save. The pages
  are in `evals/cases/`. `evals/scoring.py` matches and scores; `tests/unit/test_evals.py` tests both.
- To add or change a calendar, read the events from the page yourself. Don't copy them from a run.
  This repo is public: leave out descriptions and contact details.
- A score with nothing to measure is left out of the average: `EventsFound` in a week with no events,
  `DateAndTimeCorrect` when no event was found, and `NoExtraEvents` when events were missed and none
  were saved. In a week with no events, saving none scores 100% on `NoExtraEvents`.
- An event saved twice lowers `NoDuplicates`, not `NoExtraEvents`.
- The Harvard SEAS page is the workflow's fallback page, not its filtered one (see `robots.txt` above).
- The Harvard Book Store and MIT Museum pages are written by hand, from what the live pages showed
  on 2026-12-30.
- A failed model call counts as a crashed case, not a low score.

## Reference

<!-- interface:start (generated: standards/conformance-tests/workflow_interface.py) -->

### Settings

`Context` (`context.py`): settings for a run. Fields left out use their defaults.

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `storage_root` | `str` | computed | Local path or bucket URL for saved pages and the extraction cache. Default: $IRL_EVENTS_DIGEST_STORAGE_ROOT, else data/storage/irl-events-digest. |
| `database_url` | `str` | computed | SQLAlchemy URL for the events and review_queue tables. Default: $IRL_EVENTS_DIGEST_DATABASE_URL, else sqlite:///data/db/irl-events-digest/events.db. |
| `model` | `str` | `'anthropic/claude-haiku-5.5'` | Claude model used for extraction |
| `run_date` | `date` | computed | First day of the 7-day window. Default: today in America/New_York. |
| `use_unlocker` | `bool` | `True` | Fall back to Bright Data when a page is blocked (paid; on by default). |
| `send_email` | `bool` | `True` | Email the digest to $IRL_EVENTS_DIGEST_RECIPIENT; skipped when that is not set. Either way it is saved. |

### `digest` tables

**`events`** (`Event`): A row of the ``events`` table: one showing of one event on one calendar. Key: ``(source, title_key, start)``.

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `source` | `str` | required | The calendar it came from, e.g. MIT Open Learning. |
| `title_key` | `str` | required | The title, lowercased without punctuation. |
| `start` | `datetime` | required | Start time (stored in UTC); midnight US Eastern when all_day. |
| `title` | `str` | required | The event's title, as written. |
| `source_url` | `str` | required | The page the event was read from. |
| `end` | `datetime \| None` | `None` | End time; null if not given. |
| `all_day` | `bool` | `False` | True when there is no start time: all day, or time not listed. |
| `location` | `str` | `''` | Venue or address; empty if not given. |
| `price` | `str` | `''` | Price as written; empty if not given. |
| `description` | `str` | `''` | Description; empty if not given. |
| `signup_url` | `str` | `''` | Event or sign-up page; empty if not given. |
| `extraction_confidence` | `float` | required | LLM confidence, 0-1; 1 for events parsed from a JSON API. |
| `first_seen` | `date \| None` | `None` | Run date of the first run that found it. |

**`review_queue`** (`ReviewItem`): A row that was not loaded, with the reason. Key: ``(source_file, item)``.

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `source_file` | `str` | required | Saved page the row came from. |
| `item` | `int` | required | 1-based position among this file's review items. |
| `source` | `str` | required | The calendar it came from. |
| `kind` | `str` | required | validation_error or low_confidence. |
| `reason` | `str` | required | Why the row was not loaded. |
| `raw` | `dict[str, Any] \| str` | required | The row as the LLM or API returned it. |
| `extraction_confidence` | `float \| None` | `None` | LLM confidence, 0-1. |

<!-- interface:end -->
