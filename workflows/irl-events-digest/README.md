# irl-events-digest

## Description

Reads 12 Boston-area event calendars and saves the events of the next 7 days to the `events`
table. **Digest** fetches each calendar (see `digest/sources.py`), has Claude extract the events
(Venture Lane's JSON API is parsed in code), saves them, and emails them as today's events and
the rest of the week, with calendar links and the calendars it couldn't read, saying whether
scraping or extraction failed. A calendar that blocks the local browser is fetched through Bright
Data (paid).

## Workflow steps

<!-- graph:start (generated: standards/conformance-tests/workflow_interface.py) -->

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	scrape_harvard_book_store(scrape_harvard_book_store)
	extract_harvard_book_store(extract_harvard_book_store)
	scrape_bso(scrape_bso)
	extract_bso(extract_bso)
	scrape_mit_museum(scrape_mit_museum)
	extract_mit_museum(extract_mit_museum)
	scrape_harvard_fas(scrape_harvard_fas)
	extract_harvard_fas(extract_harvard_fas)
	scrape_venture_lane(scrape_venture_lane)
	extract_venture_lane(extract_venture_lane)
	scrape_mit_open_learning(scrape_mit_open_learning)
	extract_mit_open_learning(extract_mit_open_learning)
	scrape_amc_boston(scrape_amc_boston)
	extract_amc_boston(extract_amc_boston)
	scrape_berkman_klein(scrape_berkman_klein)
	extract_berkman_klein(extract_berkman_klein)
	scrape_harvard_gazette(scrape_harvard_gazette)
	extract_harvard_gazette(extract_harvard_gazette)
	scrape_harvard_seas(scrape_harvard_seas)
	extract_harvard_seas(extract_harvard_seas)
	scrape_venture_cafe(scrape_venture_cafe)
	extract_venture_cafe(extract_venture_cafe)
	scrape_ai_tinkerers(scrape_ai_tinkerers)
	extract_ai_tinkerers(extract_ai_tinkerers)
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
	extract_ai_tinkerers --> merge;
	extract_amc_boston --> merge;
	extract_berkman_klein --> merge;
	extract_bso --> merge;
	extract_harvard_book_store --> merge;
	extract_harvard_fas --> merge;
	extract_harvard_gazette --> merge;
	extract_harvard_seas --> merge;
	extract_mit_museum --> merge;
	extract_mit_open_learning --> merge;
	extract_venture_cafe --> merge;
	extract_venture_lane --> merge;
	merge --> render;
	render --> export;
	scrape_ai_tinkerers --> extract_ai_tinkerers;
	scrape_amc_boston --> extract_amc_boston;
	scrape_berkman_klein --> extract_berkman_klein;
	scrape_bso --> extract_bso;
	scrape_harvard_book_store --> extract_harvard_book_store;
	scrape_harvard_fas --> extract_harvard_fas;
	scrape_harvard_gazette --> extract_harvard_gazette;
	scrape_harvard_seas --> extract_harvard_seas;
	scrape_mit_museum --> extract_mit_museum;
	scrape_mit_open_learning --> extract_mit_open_learning;
	scrape_venture_cafe --> extract_venture_cafe;
	scrape_venture_lane --> extract_venture_lane;
	send_email --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```

<!-- graph:end -->

| Node | What it does | Components | Clients | Custom logic |
| --- | --- | --- | --- | --- |
| `scrape_*` (one per calendar) | Fetches the calendar's page, or reuses today's saved copy, and saves it. Harvard Book Store lists one month at a time, so it reads each month in the window | [`web_scraper`](../../components/web_scraper/README.md) | [`storage`](../../clients/storage/README.md) | Page cleanup; a fallback page for some calendars; month pages |
| `extract_*` (one per calendar) | Reads the saved page and keeps the events of the next 7 days. Fetches nothing, and does nothing if scraping failed | [`text_to_structured_data`](../../components/text_to_structured_data/README.md) | [`storage`](../../clients/storage/README.md), [`llm`](../../clients/llm/README.md) | Date window and evening filters; a parser for Venture Lane's JSON API, which skips the LLM |
| `merge` | Joins the calendars' events, dropping repeats | – | – | All of it: matches on calendar, title and start time, and fills gaps from a repeat |
| `render` | Builds the email | – | – | All of it: today and rest-of-week layout, calendar links, unread calendars |
| `export` | Saves the digest, the events and the rows that need review | – | [`storage`](../../clients/storage/README.md), [`database`](../../clients/database/README.md) | Keeps an event's first-seen date |
| `send_email` | Emails the digest | [`email_sender`](../../components/email_sender/README.md) | – | Skips sending when it's turned off or there is no recipient |

## Workflow params

| Param | Default | What it changes |
| --- | --- | --- |
| `send_email` | `True` | Emails the digest. When off, it is only saved |
| `use_unlocker` | `True` | Uses Bright Data (paid) when the local browser can't read a page |
| `model` | `anthropic/claude-haiku-5.5` | Claude model that extracts the events |

## Workflow output

**Action:** an email to the address in `IRL_EVENTS_DIGEST_RECIPIENT`, listing today's events and the
rest of the week, with sign-up and calendar links, and the calendars it couldn't read.

With `--scheduled`, for runs nobody watches, it saves to an S3 bucket and a database server such as
Supabase. It stops before anything paid if a setting is missing, fails if the email isn't sent, and
prints nothing private.

## Integration tests

- **Runs from start to finish:** runs the workflow on one real calendar with a real model, without
  sending the email. Passes when the calendar is read with no errors.
- **Reads the calendars that block the local browser:** runs Harvard Book Store and MIT Museum the
  same way, through Bright Data. Passes when each is read with no errors.

## Evals

The dataset is 10 saved calendars with 33 known events. There is one for each calendar that can be
read and needs the LLM. Eight pages were saved on 2026-12-29 and cut down to event names, dates,
times, places and links; Harvard Book Store's and MIT Museum's are written by hand from the live
pages. Each has a fixed "today" and lists events both inside and outside that week.

A saved event matches a known one when the titles match, ignoring case and punctuation, or when one
title contains the other. If a title repeats, the closest date and time is matched first.

| Metric | What it measures | Target |
| --- | --- | --- |
| `EventsFound` | Share of the calendar's real events that it found | 95% |
| `NoExtraEvents` | Share of the events it saved that are on the calendar, in the right week | 95% |
| `DateAndTimeCorrect` | Share of the events it found with the right date and start time | 98% |
| `NoDuplicates` | Share of calendars with no event listed twice | 100% |
| `duration_s` | Time per calendar, in seconds | TBD |

## Cost metrics

A paid AI model reads the event calendars, and Bright Data ($0.0015 a request) fetches the ones
that block the local browser. Measured on one full run of all 12 calendars with the default
settings.

| Metric | What it measures | Target |
| --- | --- | --- |
| `cost_usd` | Cost per workflow run with the default settings, in USD (all 12 calendars, Bright Data included) | $0.50 |

## Limitations

- Harvard FAS Science is unread: its events page was gone ("Page not found") on 2026-12-30.
- Harvard Book Store and MIT Museum can only be read through Bright Data. Harvard's bot protection
  sometimes rejects it, and then that calendar is listed as unread.
- A Harvard Book Store page with no Science Book Talks counts as read, so a change to its layout
  could go unnoticed.
- Reads listing pages only, not event pages: details they leave out stay empty, and links that
  appear only after scrolling or paging are missed.
- "Sign up required" is "Yes" whenever the event has a link, which may only be its own page.
- An event with no listed time is marked all day.
- A date with no year is read as the year that fits the listing, which can be wrong.
- The same event on two calendars is listed twice.
- AMC Boston lists some trips outside Boston; they are kept.
