# healthtech-market-landscape-boston

Builds a market map of Boston-area healthcare and health tech companies, for market research. Workflow 1,
**Discovery**, finds the companies; Workflow 2, Enrichment, is planned.

Discovery reads three research reports and scrapes investors' portfolio pages, all in parallel,
then merges them and writes the `companies` table:

```
START ─┬─ extract_incumbents ─┐
       ├─ extract_big_tech ───┤
       ├─ extract_landscape ──┼─► merge ─► export ─► END
       └─ scrape_vc (×firm) ──┘
```

- Sources are defined in `discovery/sources.py` (report prefix, row model, CSV columns,
  archetype). Each `extract_<source>` node takes the newest
  `research/reports/<source>_<YYYY-MM-DD>.md` and sends it to Claude through the
  `text_to_structured_data` component (in ~8,000-character chunks; the instructions give the CSV
  column order). Output is cached under `cache/extract/`, so unchanged reports make no API calls.
  A missing report is logged as an error; the other sources still run.
- Each row gets a `key`: its website domain, or `name:<normalized name>` if it has no website. Big
  tech units are keyed `<parent>/<unit>` (e.g. `alphabet/isomorphic-labs`), since several share
  the parent's site.
- Investors are listed in `discovery/vc_firms.yaml`: VC firms, accelerators and corporate venture
  arms, each with its portfolio `urls`, a `focus` (`health_only` or `multi_sector`) and browser
  `actions` for pagination within a page (for example click "Load more" or scroll until the list
  stops growing). Several `urls` cover pagination across pages. START sends one `scrape_vc` task
  per firm (LangGraph `Send`), all in parallel. Each task fetches its firm's pages through the
  `web_scraper` component (at most four browsers at once), saves each to `snapshots/vc/<firm>-<n>_<YYYY-MM-DD>.md` (images become
  their alt text, since some pages name companies only in logos), and extracts companies with
  `text_to_structured_data`. Multi-sector firms keep only health companies. A same-day snapshot is
  reused instead of fetched, and extraction is cached, so a rerun on the same day makes no fetches
  and no API calls. A page that fails, or pages with no companies, are logged as an error and
  that firm contributes nothing this run. VC rows are keyed like report rows and get archetype
  `unclassified` and source `vc_<firm>`.
- `merge` dedupes across sources by key, folding a row without a website into a company with the
  same normalized name. It keeps every source, and the lowest extraction confidence. Report rows
  come first, so a company in a report keeps that report's archetype.
- `export` writes the full rows to `extracted_<source>` and `extracted_vc`, rejects and in-source
  duplicates to `review_queue`, and companies to `companies` with `first_seen`, `last_seen` and
  `status` (`new` on the first day, then `active`; `missing` when no longer found, never deleted).

```bash
uv run python -m healthtech_market_landscape_boston.discovery   # from the workspace root
uv run pytest workflows/healthtech-market-landscape-boston      # add -m integration for a live scrape
```

Nodes get `storage`, `db`, `llm`, the scraper's backends and `run_date` from the runtime `Context`
(`context.py`), which holds plain settings (including `model`, the Claude model, and
`use_unlocker`, which turns on the paid Bright Data fallback for blocked pages such as Cigna's).
Claude credentials come from `ANTHROPIC_API_KEY` or an `ant auth login` sign-in. Scraping needs
the local browser (`uv run crawl4ai-setup`, once).

Weak VC sources, noted in `vc_firms.yaml`: Techstars (only the first 24 companies load), 500
Global and a16z (logos only), and Cigna (blocked without `use_unlocker`). In Studio (`make studio` from the workspace root) this graph is
`healthtech_discovery`. Data goes to the git-ignored `data/` folder unless these are set:

| Env var | Default |
| --- | --- |
| `HEALTHTECH_MARKET_LANDSCAPE_BOSTON_STORAGE_ROOT` | `data/storage/healthtech-market-landscape-boston` |
| `HEALTHTECH_MARKET_LANDSCAPE_BOSTON_DATABASE_URL` | `sqlite:///data/db/healthtech-market-landscape-boston/companies.db` |
