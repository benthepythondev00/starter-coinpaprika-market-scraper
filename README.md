# CoinPaprika Market Scraper Starter: Python and Node.js CLI for Crypto Prices and Market Caps

Look up cryptocurrency ranks, prices, market caps, supply, 24h volume and 24h percentage change with the [CoinPaprika Market Scraper Apify Actor](https://apify.com/benthepythondev/coinpaprika-market-scraper) in one terminal command. Each row returns `coin_id`, `name`, `symbol`, `rank`, `circulating_supply`, `total_supply`, `max_supply`, `last_updated`, `price_usd`, `volume_24h`, `market_cap_usd`, `percent_change_24h`, `source` and `scraped_at`, plus starter fields `coinpaprika_url`, `data_age_minutes`, `volume_market_cap_ratio`, `circulating_supply_pct` and run-level totals. Python 3.9+ and Node.js 18+ clients share the same flags and have no third-party dependencies. The Actor reads the public keyless `https://api.coinpaprika.com/v1/tickers?quotes=USD` endpoint, so you need only a free Apify API token.

The upstream feed returned 2,000 tickers on December 17, 2026. The Actor fetches that feed, filters rows client-side on `name`, `symbol` or `id`, and saves at most `maxResults` rows. The default input is `{"query": "bitcoin", "maxResults": 3}` and returns Bitcoin, Wrapped Bitcoin and Bitcoin Cash. When a query matches nothing, the Actor saves one `{"status": "no_results", ...}` row and still finishes SUCCEEDED; both CLIs detect that sentinel and report 0 coin records.

Last verified: December 17, 2026 against live Actor `ktTTOfmkb6Sw1bcaS`, build `1.0.2`, run `S93KtZxGDIPmlbbdp` (3 rows) and no-match run `6z7IyqbKBLb2fAg9h` (1 sentinel row).

## Quick start

1. Create a free Apify account and copy an API token from [Apify Console - API and Integrations](https://console.apify.com/settings/integrations). The Free plan includes $5 of monthly platform usage.
2. Export the token in your shell:

```bash
export APIFY_TOKEN="apify_api_..."
```

3. Fetch the default 3 rows with Python or Node.js:

```bash
python3 python/coinpaprika_market_cli.py
node node/coinpaprika_market_cli.mjs
```

4. Fetch 20 coins matching a query and write JSON plus CSV:

```bash
python3 python/coinpaprika_market_cli.py --query bitcoin --max-results 20 --output coins.json --csv coins.csv
```

5. Fetch the first 3 coins from the whole feed without a filter:

```bash
node node/coinpaprika_market_cli.mjs --query "" --max-results 3
```

Both commands print a JSON array of coin rows. Add `--output coins.json` to save the full rows or `--csv coins.csv` to write a flat table for a spreadsheet, database or join.

### curl equivalent

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~coinpaprika-market-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.00605&memory=512" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query":"bitcoin","maxResults":3}'
```

For 20 rows use `maxResults=20` and `maxTotalChargeUsd=0.04005`.

## What is included

| File | Purpose |
| --- | --- |
| `python/coinpaprika_market_cli.py` | Zero-dependency Python 3.9+ CLI for `run-sync-get-dataset-items`, with `--query`, dry-run preview, computed charge cap, JSON and CSV output |
| `node/coinpaprika_market_cli.mjs` | Zero-dependency Node.js 18+ ESM CLI with the same flags, validation, charge cap and dry-run output |
| `examples/sample-input.json` | Ready input for the default 3 Bitcoin-related rows |
| `examples/sample-output.json` | Three real rows from live Actor run `S93KtZxGDIPmlbbdp` on December 17, 2026 (dataset `h9U8FAZpCqs6NSErN`), plus starter derived fields |
| `tests/test_starter.py` | Offline unit tests for input clamping, cost caps, derived fields, sentinel filtering, CSV output, sample contracts and both CLIs in dry-run mode |
| `docs/starter-research.md` | Live pricing, adjacent listings, upstream source behavior, CoinPaprika data rights and verification notes |
| `schema/input-schema.json` | Input schema copied from the Actor package |
| `schema/dataset-schema.json` | Dataset view schema copied from the Actor package |
| `schema/output-schema.json` | Output schema copied from the Actor package |
| `schema/actor-snapshot.json` | Live Actor identity, per-plan pricing, sample run and no-match run snapshot |
| `skills/coinpaprika-market-scraper-starter/SKILL.md` | Agent Skill for coding assistants |
| `llms.txt` | Short machine-readable map for coding agents |

## CLI options

| Option | Python | Node.js | Description |
| --- | --- | --- | --- |
| Query | `--query bitcoin` | `--query bitcoin` | Optional case-insensitive substring matched against `name`, `symbol` or `coin_id` inside the fetched feed. Default `bitcoin`. Pass `--query ""` to keep all coins. |
| Max results | `--max-results 3` | `--max-results 3` | Maximum records saved by the Actor, 1 to 1000 (default 3). |
| Spending cap | `--max-charge 0.01` | `--max-charge 0.01` | Sent as Apify `maxTotalChargeUsd`. Default: computed worst case from `maxResults` and memory. |
| Timeout | `--timeout 300` | `--timeout 300` | Apify run timeout in seconds. |
| Memory | `--memory 512` | `--memory 512` | Apify run memory in MB (default 512, keeps `apify-actor-start` at one event). |
| Token | `--token ...` | `--token ...` | Apify token. Default: `APIFY_TOKEN` environment variable. |
| JSON file | `--output coins.json` | `--output coins.json` | Write full rows to a file. |
| CSV file | `--csv coins.csv` | `--csv coins.csv` | Write the flat market table. |
| Dry run | `--dry-run` | `--dry-run` | Print the exact request, input and charge cap without calling Apify. |

Examples:

```bash
# Preview the request and spending cap before running
python3 python/coinpaprika_market_cli.py --dry-run

# Filter the feed and write JSON plus CSV
node node/coinpaprika_market_cli.mjs --query ethereum --max-results 10 --output eth.json --csv eth.csv

# Fetch the first 20 coins without a query filter
python3 python/coinpaprika_market_cli.py --query "" --max-results 20

# Set a lower spending ceiling than the computed worst case
python3 python/coinpaprika_market_cli.py --max-results 20 --max-charge 0.02
```

## Output and derived fields

Every row keeps the Actor fields:

| Field | Meaning |
| --- | --- |
| `coin_id` | CoinPaprika coin identifier, for example `btc-bitcoin`. |
| `name` | Coin name from CoinPaprika. |
| `symbol` | Ticker symbol, for example `BTC`. |
| `rank` | CoinPaprika market rank as an integer when available. |
| `circulating_supply` | Circulating supply when CoinPaprika provides it; `null` when it is missing. |
| `total_supply` | Total supply when CoinPaprika provides it. |
| `max_supply` | Maximum supply; `0` can appear when the source has no fixed maximum. |
| `last_updated` | UTC timestamp when CoinPaprika refreshed the ticker. |
| `price_usd` | Current USD price from `quotes.USD.price`. |
| `volume_24h` | 24 hour USD trading volume from `quotes.USD.volume_24h`. |
| `market_cap_usd` | USD market cap from `quotes.USD.market_cap`. |
| `percent_change_24h` | 24 hour change as a percentage number, for example `-1.54` means -1.54%. |
| `source` | Constant `CoinPaprika`. |
| `scraped_at` | UTC ISO timestamp when the Actor built the row. |

The starter adds fields that make a market export easier to join, filter and load into a spreadsheet or database:

| Field | Meaning |
| --- | --- |
| `coinpaprika_url` | Coin detail page, `https://coinpaprika.com/coin/{coin_id}/`, or `null` when `coin_id` is empty |
| `data_age_minutes` | Whole minutes between `last_updated` and `scraped_at`, clamped to 0, or `null` when either timestamp is missing or invalid |
| `volume_market_cap_ratio` | `volume_24h / market_cap_usd` rounded to 6 decimals, or `null` when the volume or market cap is missing or the market cap is not positive |
| `circulating_supply_pct` | `circulating_supply / max_supply * 100` rounded to 4 decimals, or `null` when either supply is missing or `max_supply` is not positive |
| `records_returned` | Number of coin rows in the run, excluding the `no_results` sentinel |
| `total_market_cap_usd` | Sum of `market_cap_usd` across the returned coin rows |
| `total_volume_24h_usd` | Sum of `volume_24h` across the returned coin rows |
| `top_rank` | Smallest numeric `rank` in the returned rows, or `null` when no row has a numeric rank |
| `gainers_returned` | Rows with `percent_change_24h` greater than 0 |
| `losers_returned` | Rows with `percent_change_24h` less than 0 |

The Actor stores the upstream ticker values as it receives them. The starter preserves every Actor field and adds the derived fields rather than rewriting Actor output.

## Query behavior, market coverage and limits

The Actor calls `https://api.coinpaprika.com/v1/tickers?quotes=USD` without pagination parameters. On December 17, 2026 that endpoint returned 2,000 ticker objects. The Actor maps 12 source paths into output fields and adds `source` and `scraped_at`.

The `query` filter is client-side. It checks `name`, `symbol` and `coin_id` with a case-insensitive substring match after fetching the feed, then slices the matches to `maxResults`. On December 17, 2026 the query `bitcoin` matched 17 coins, including Wrapped Bitcoin, Bitcoin Cash, Bitcoin SV and several bridged or meme coins. Set `maxResults` high enough to see more than the first three matches, or pass `--query ""` to read from the feed from its first row.

When the feed returns no usable response after retries, the Actor fails the run with an error. When the request succeeds but no row matches the query, the Actor writes one sentinel row:

```json
{"status": "no_results", "message": "The run finished and found no results for this input."}
```

Both CLIs remove that sentinel row, print `0 coin records returned` and write an empty JSON array or CSV with only the header. This keeps downstream code from treating the sentinel as a coin.

The Actor stores each row separately in the default dataset. A run with `maxResults` above the number of matching rows returns only the matches that exist. Supply fields can be null or `0` in the source; BTC returned `circulating_supply: null` and WBTC returned `max_supply: 0` on December 17, 2026, so `circulating_supply_pct` is `null` for those rows.

## Cost formula

The Actor uses pay-per-event pricing with no monthly fee:

| Event | Free | Bronze | Silver | Gold | Platinum | Diamond |
| --- | --- | --- | --- | --- | --- | --- |
| `apify-actor-start` | $0.00005 | $0.000045 | $0.0000425 | $0.00004 | $0.0000375 | $0.000035 |
| `apify-default-dataset-item` | $0.002 | $0.0018 | $0.0017 | $0.0016 | $0.0015 | $0.0014 |

The Free plan price is $2.00 per 1,000 results. The Store page lists "from $1.60 / 1,000 results", which is the Gold plan rate; the Diamond plan rate is $1.40 per 1,000 results. The start event is charged once per GB of memory, minimum one event.

The starter requests `memory=512` so the start event is charged once and sends `maxTotalChargeUsd` equal to `ceil(memory / 1024) * $0.00005 + maxResults * $0.002` on the Free plan. For the default `maxResults=3` the cap is `$0.00605`; for `maxResults=1` it is `$0.00205`; for `maxResults=20` it is `$0.04005`; for the schema maximum `maxResults=1000` it is `$2.00005`. The cap is a ceiling, not a fixed charge: Apify charges only for the result rows the Actor actually saves. Use `--dry-run` to inspect the exact request and cap before running, and `--max-charge` to set your own lower ceiling.

## What the Actor does, and what it does not do

The Actor validates `maxResults` as an integer clamped to 1 to 1000 (default 3), sends a GET request to `https://api.coinpaprika.com/v1/tickers?quotes=USD` with a 90 second timeout, retries transient timeouts, 408, 425, 429, 500, 502, 503 and 504 responses up to 4 attempts with linear backoff, normalizes each ticker into `coin_id`, `name`, `symbol`, `rank`, `circulating_supply`, `total_supply`, `max_supply`, `last_updated`, `price_usd`, `volume_24h`, `market_cap_usd`, `percent_change_24h`, `source` and `scraped_at`, applies the optional client-side `query` filter, slices to `maxResults` and saves each row separately to the default dataset.

It does not return historical prices, OHLC candles, exchange lists, global market statistics, coin descriptions, social links or images. It does not paginate beyond the single `/v1/tickers` feed and does not accept CoinPaprika API keys. It does not require a CoinPaprika account, login or API key.

## Data rights and attribution

The Actor reads the official CoinPaprika API endpoint above. CoinPaprika's [API plans page](https://docs.coinpaprika.com/api-plans) lists the tier rules checked on December 17, 2026: the Free plan includes 20,000 calls per month and personal use; commercial use inside the customer's company requires a paid plan; redistribution or sharing data requires an Enterprise contract. The [CoinPaprika API FAQ](https://docs.coinpaprika.com/faq) confirms the 10 requests/second per IP global limit, 20,000 calls per month on Free, and the same commercial and redistribution rules. CoinPaprika's [Terms of Use](https://coinpaprika.com/terms) restrict copying, scraping or redistributing site content outside the service terms, and the API plans define the permitted API usage.

Check the current CoinPaprika plans and terms before building a commercial product or republishing rows. Preserve `source` and `scraped_at`, link back to CoinPaprika, and do not resell or redistribute data beyond your plan rights. This starter is an independent MIT-licensed project and is not affiliated with or endorsed by CoinPaprika or Apify.

## Who is this for?

Developers building a crypto price dashboard, market cap ranking or portfolio monitor; analysts tracking CoinPaprika ranks and 24 hour changes; data engineers exporting a quick CSV snapshot; and spreadsheet users who want normalized crypto market rows without writing an API client by hand.

## FAQ

### What is the CoinPaprika Market Scraper API?

It is an Apify Actor that returns cryptocurrency market rows from CoinPaprika as normalized JSON. Each row contains `coin_id`, `name`, `symbol`, `rank`, `circulating_supply`, `total_supply`, `max_supply`, `last_updated`, `price_usd`, `volume_24h`, `market_cap_usd`, `percent_change_24h`, `source` and `scraped_at`. You call it with a free Apify API token and the public CoinPaprika ticker endpoint needs no key.

### How many coins are in the CoinPaprika ticker feed?

The upstream API returned 2,000 ticker objects in one response on December 17, 2026. The Actor does not paginate, so a run reads that one response and saves at most `maxResults` rows (schema maximum 1000). For a query like `bitcoin`, the Actor matches 17 coins in the feed and returns the first `maxResults` matches.

### Does `query` search the whole market?

The `query` filter runs on the fetched ticker list and checks `name`, `symbol` and `coin_id` with a case-insensitive substring match. It does not use CoinPaprika's search endpoint and it does not search historical data, descriptions or exchanges. A query that matches nothing returns the single `no_results` sentinel row, which the starter filters out to 0 coin records.

### Why is `circulating_supply_pct` null for Bitcoin?

CoinPaprika returned `circulating_supply: null` for BTC and `max_supply: 0` for Wrapped Bitcoin in the live probe on December 17, 2026. The starter computes `circulating_supply_pct` only when both supplies are numeric and `max_supply` is positive; otherwise it returns `null` instead of guessing. The raw Actor fields are preserved unchanged.

### Why did my no-match run succeed with one row?

The Actor catches an empty result and writes `{"status": "no_results", "message": "The run finished and found no results for this input."}` so a caller can tell "nothing found" from a failed run. The starter removes that row and reports `0 coin records returned`; if you call the Actor directly, check for `status == "no_results"` before treating a row as a coin.

### How do I get the CoinPaprika coin page link and data freshness?

The starter adds `coinpaprika_url` from `coin_id` using `https://coinpaprika.com/coin/{coin_id}/` and `data_age_minutes` from `last_updated` minus `scraped_at`. The first live sample row links to `https://coinpaprika.com/coin/btc-bitcoin/` and had `data_age_minutes` equal to 0 because CoinPaprika refreshed the ticker within the same minute.

### How much does a run cost?

On the Apify Free plan, `$0.00005` for the start event plus `$0.002` per result row ($2.00 per 1,000 results). The starter's default `maxResults=3` sets a worst-case cap of `$0.00605`, while `maxResults=20` sets `$0.04005` and `maxResults=1000` sets `$2.00005`. The Store page lists "from $1.60 / 1,000 results" on the Gold plan. Preview the request with `--dry-run` before running.

### Can I export the rows to CSV?

Yes. Add `--csv coins.csv`. The CSV columns are `coin_id, name, symbol, rank, circulating_supply, total_supply, max_supply, last_updated, price_usd, volume_24h, market_cap_usd, percent_change_24h, source, scraped_at, coinpaprika_url, data_age_minutes, volume_market_cap_ratio, circulating_supply_pct, records_returned, total_market_cap_usd, total_volume_24h_usd, top_rank, gainers_returned, losers_returned`.

### Does the Actor need a CoinPaprika account or API key?

No. The Actor reads the public `api.coinpaprika.com` ticker endpoint without a CoinPaprika key. You need only a free Apify API token. CoinPaprika's plan rules still apply to how you use and share the data.

### Can I schedule it or run it from a workflow?

Yes. Save an Apify task with your `query` and `maxResults`, schedule it in Apify, or call the documented Apify API endpoint from your own service, cron job, n8n, Make or Zapier. Both scripts have no third-party dependencies and exit non-zero on input or API errors.

### Is this an official product of CoinPaprika or Apify?

No. This is an independent MIT-licensed starter and an independent Apify Actor that read the public CoinPaprika API. It is not affiliated with or endorsed by CoinPaprika or Apify. Check the current CoinPaprika terms, plan limits and data rights before commercial use or redistribution.

## Attribution and data source

- Apify Actor: [CoinPaprika Market Scraper - Crypto Prices and Caps](https://apify.com/benthepythondev/coinpaprika-market-scraper)
- Upstream source: [CoinPaprika](https://coinpaprika.com/) and the [coin detail pages](https://coinpaprika.com/coin/btc-bitcoin/)
- Upstream ticker API used by the Actor: [api.coinpaprika.com/v1/tickers](https://api.coinpaprika.com/v1/tickers?quotes=USD)
- CoinPaprika API rules: [API plans](https://docs.coinpaprika.com/api-plans), [API FAQ](https://docs.coinpaprika.com/faq) and [Terms of Use](https://coinpaprika.com/terms)
- Independent MIT-licensed starter, not an official CoinPaprika or Apify product.

## Related links

- [CoinPaprika Market Scraper on Apify Store](https://apify.com/benthepythondev/coinpaprika-market-scraper)
- [Actor markdown twin](https://apify.com/benthepythondev/coinpaprika-market-scraper.md)
- [Actor OpenAPI definition](https://apify.com/benthepythondev/coinpaprika-market-scraper/api/openapi)
- [Apify API token and integrations](https://console.apify.com/settings/integrations)
- [Apify run-sync-get-dataset-items API](https://docs.apify.com/api/v2#/reference/actors/run-collection/run-sync-get-dataset-items)
- [Other Apify Actors by benthepythondev](https://apify.com/benthepythondev)
- [Crypto Intelligence - CoinGecko Market Data](https://apify.com/benthepythondev/crypto-intelligence)
- [CoinGecko Crypto Intelligence - Prices and AI Scores](https://apify.com/benthepythondev/coingecko-crypto-intelligence)
- [Yahoo Finance Scraper](https://apify.com/benthepythondev/yahoo-finance-scraper)

## Development

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
```

The tests call no external API. Live checks use `APIFY_TOKEN`, and `--dry-run` never reads it. MIT licensed.
