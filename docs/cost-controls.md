# Cost controls

Two services charge per use: OpenRouter and Bright Data. **Each has a hard limit set in its own
portal, not in our code,** so a bug or a runaway agent can't get past it.

| Service | Used for | Limit | Where to change it |
| --- | --- | --- | --- |
| OpenRouter | Every LLM call: Claude, OpenAI and Gemini | Dollars per day, on the API key | [API keys](https://openrouter.ai/settings/keys) |
| Bright Data | Web pages that block the local browser | Requests per day, on the zone (`BRIGHTDATA_ZONE`) | [Zones](https://brightdata.com/cp/zones) |

The portals hold the current limits, so the amounts aren't repeated here.

## LLM calls: OpenRouter

- All LLM calls go through the [`llm` client](../clients/llm/README.md) with one key,
  `OPENROUTER_API_KEY`. Tests, evals, workflows and agents share its daily limit.
- **When the limit is reached,** calls raise `BudgetExceededError` and the workflow run stops. The limit
  resets at midnight UTC.
- Spending can go slightly over, because calls that are already running still finish.
- Don't add keys for Anthropic, OpenAI or Gemini. Calls made with them would bypass the limit.

## Web scraping: Bright Data

- Scraping tries a free local browser first. Bright Data is only the fallback, at about $0.0015 a
  request.
- Each workflow's `use_unlocker` setting turns it on or off. `irl-events-digest` has it on by
  default; `healthtech-news-events` has it off.
- **When the limit is reached,** pages that need Bright Data fail, and the error says the usage limit is
  reached. Other pages still load in the local browser.
- Setup and pricing: [`brightdata-setup.md`](../components/web_scraper/docs/brightdata-setup.md).

## Other services

These don't charge per call, but their account settings can lead to a bill.

| Service | Keep costs down by |
| --- | --- |
| Claude subscription (coding agents) | Turning off extra usage, or capping it |
| Supabase (database) | Staying on the free plan, or keeping the spend cap on if it's a paid plan |
| AgentMail (email) | Staying on the free plan: 100 emails a day, 3,000 a month, each with a "Sent via AgentMail" footer |
| GitHub Actions | Setting the Actions budget to $0. Public repos are free; private ones get a monthly allowance |

The FDA, SEC and arXiv services are free.

## Rules for agents

- **If a limit is reached, stop.** Don't retry or look for a way around it. Say so in the pull request.
- **Run paid checks when the change needs them,** in scheduled runs too, following
  [When to run integration tests and evals](../standards/docs/testing.md#when-to-run-integration-tests-and-evals).
- **Check cheaply first.** Run the unit tests, which are free, before anything paid.
- **A new paid service needs its own limit,** set in its portal before first use. Add it to this page.

## Daily budget for checks

Integration tests, evals and trial workflow runs have a default budget of **$1 a day in total**, not
per task or per run. It's a ceiling, not a target: **ideally the actual spend comes in much lower**,
because several processes run each day and share it.

Before a paid check, see what's been spent today and what's left (free, resets at midnight UTC). Never
print the key. On your machine, load it first with `set -a; . ./.env; set +a`:

```bash
curl -s https://openrouter.ai/api/v1/key -H "Authorization: Bearer $OPENROUTER_API_KEY" \
  | jq '.data | {usage_daily, limit_remaining}'
```

- This counts all LLM spending on the key, including workflow runs. Add about $0.0015 for each Bright
  Data request.
- Estimate a check's cost from the README's Cost metrics or an earlier run. If it might not fit in
  what's left, don't start it.
- If one check would use most of the day's budget, run fewer cases, or ask first.

## Checking what was spent

Integration tests, evals and workflow runs save their cost to the metrics database, and the web app
shows it. The OpenRouter and Bright Data portals have the actual charges.
