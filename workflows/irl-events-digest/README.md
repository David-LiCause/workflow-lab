---
requires_integration_tests: true  # talks to an API, website or database
requires_evals: true  # an AI model produces the output
---

# irl-events-digest

## Description

Reads 12 Boston-area event calendars and saves the events of the next 7 days to the `events`
table. **Digest** fetches each calendar (see `digest/sources.py`), has Claude extract the events
(Venture Lane's JSON API is parsed in code), saves them, and emails them as today's events and
the rest of the week, with calendar links and the calendars it couldn't read.

## Interface

<!-- interface:start (generated: standards/conformance-tests/workflow_interface.py) -->

### Inputs

`Context` (`context.py`): settings for a run. Fields left out use their defaults.

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `storage_root` | `str` | computed | Local path or bucket URL for saved pages and the extraction cache. Default: $IRL_EVENTS_DIGEST_STORAGE_ROOT, else data/storage/irl-events-digest. |
| `database_url` | `str` | computed | SQLAlchemy URL for the events and review_queue tables. Default: $IRL_EVENTS_DIGEST_DATABASE_URL, else sqlite:///data/db/irl-events-digest/events.db. |
| `model` | `str` | `'claude-haiku-5-5'` | Claude model used for extraction |
| `run_date` | `date` | computed | First day of the 7-day window. Default: today in America/New_York. |
| `use_unlocker` | `bool` | `False` | Fall back to Bright Data when a page is blocked (paid; off by default). Never used for sources that refuse automated requests. |
| `send_email` | `bool` | `True` | Email the digest to $IRL_EVENTS_DIGEST_RECIPIENT; skipped when that is not set. Either way it is saved. |

### `digest` graph

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	scrape_harvard_book_store(scrape_harvard_book_store)
	scrape_bso(scrape_bso)
	scrape_mit_museum(scrape_mit_museum)
	scrape_harvard_fas(scrape_harvard_fas)
	scrape_venture_lane(scrape_venture_lane)
	scrape_mit_open_learning(scrape_mit_open_learning)
	scrape_amc_boston(scrape_amc_boston)
	scrape_berkman_klein(scrape_berkman_klein)
	scrape_harvard_gazette(scrape_harvard_gazette)
	scrape_harvard_seas(scrape_harvard_seas)
	scrape_venture_cafe(scrape_venture_cafe)
	scrape_ai_tinkerers(scrape_ai_tinkerers)
	merge(merge)
	render(render)
	export(export)
	send_email(send_email)
	__end__([<p>__end__</p>]):::last
	__start__ --> scrape_ai_tinkerers;
	__start__ --> scrape_amc_boston;
	__start__ --> scrape_berkman_klein;
	__start__ --> scrape_bso;
	__start__ --> scrape_harvard_book_store;
	__start__ --> scrape_harvard_fas;
	__start__ --> scrape_harvard_gazette;
	__start__ --> scrape_harvard_seas;
	__start__ --> scrape_mit_museum;
	__start__ --> scrape_mit_open_learning;
	__start__ --> scrape_venture_cafe;
	__start__ --> scrape_venture_lane;
	export --> send_email;
	merge --> render;
	render --> export;
	scrape_ai_tinkerers --> merge;
	scrape_amc_boston --> merge;
	scrape_berkman_klein --> merge;
	scrape_bso --> merge;
	scrape_harvard_book_store --> merge;
	scrape_harvard_fas --> merge;
	scrape_harvard_gazette --> merge;
	scrape_harvard_seas --> merge;
	scrape_mit_museum --> merge;
	scrape_mit_open_learning --> merge;
	scrape_venture_cafe --> merge;
	scrape_venture_lane --> merge;
	send_email --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```

### `digest` outputs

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

## Run

```bash
uv run python -m irl_events_digest.digest             # from the workspace root: save and email
uv run python -m irl_events_digest.digest --no-send   # save only
```

Needs the local browser (`uv run crawl4ai-setup`, once) and Claude credentials
(`ANTHROPIC_API_KEY` or an `ant auth login` sign-in). A rerun on the same day reuses the saved
pages and cached extractions. To fetch a source again, delete its file in
`data/storage/irl-events-digest/pages/`. The digest is saved as
`data/storage/irl-events-digest/digests/digest_<run_date>.html` and `.txt`.

To email it, set these in `.env`:

- `IRL_EVENTS_DIGEST_RECIPIENT`: the one address it goes to. Left blank, nothing is sent.
- `SMTP_USERNAME` and `SMTP_PASSWORD`: the sender's login. For Gmail, use an
  [app password](../../components/email_sender/README.md#gmail-app-password).

Runs from LangGraph Studio send too, unless `send_email` is turned off.

## Known limits

- Every run with sending on emails the digest, including a rerun on the same day.
- "Sign up required" is "Yes" whenever the event has a link, which may only be its own page.
- Unread as of 2026-12-24, because the site refuses automated requests: Harvard Book Store
  (Cloudflare challenge), MIT Museum (429) and Harvard FAS Science (Akamai block on every page
  tried). Nothing works around this.
- `robots.txt`: Harvard Book Store disallows AI crawlers, and Harvard SEAS disallows the filtered
  calendar URL used here. Check the terms of use before relying on either.
- Reads listing pages only, not event pages: details they leave out stay empty, and links that
  appear only after scrolling or paging are missed.
- An event with no listed time is marked all day.
- A date with no year is read as the year that fits the listing, which can be wrong.
- A title or time changed by the site, or read differently on a later day, adds a second row.
- Events are never removed, including cancelled ones.
- The same event on two calendars is two rows.
- AMC Boston lists some trips outside Boston; they are kept.
