---
name: coinpaprika-market-scraper-starter
description: Look up cryptocurrency prices, market caps, ranks, supply, 24h volume and 24h change from CoinPaprika with the CoinPaprika Market Scraper Apify Actor. Returns JSON rows with coin_id, name, symbol, rank, circulating_supply, total_supply, max_supply, last_updated, price_usd, volume_24h, market_cap_usd, percent_change_24h, source, scraped_at plus derived coinpaprika_url, data_age_minutes, volume_market_cap_ratio, circulating_supply_pct and run totals. Use for crypto market dashboards, CSV exports, price monitoring and agent workflows in Python or Node.js. No CoinPaprika API key needed.
---

# CoinPaprika Market Scraper Starter

## What this skill does

This skill runs the public [CoinPaprika Market Scraper Apify Actor](https://apify.com/benthepythondev/coinpaprika-market-scraper) and returns cryptocurrency market rows from CoinPaprika as structured JSON. Each row carries `coin_id`, `name`, `symbol`, `rank`, `circulating_supply`, `total_supply`, `max_supply`, `last_updated`, `price_usd`, `volume_24h`, `market_cap_usd`, `percent_change_24h`, `source` and `scraped_at` plus starter fields `coinpaprika_url`, `data_age_minutes`, `volume_market_cap_ratio`, `circulating_supply_pct`, `records_returned`, `total_market_cap_usd`, `total_volume_24h_usd`, `top_rank`, `gainers_returned` and `losers_returned`. The Actor reads the public keyless `https://api.coinpaprika.com/v1/tickers?quotes=USD` endpoint, so only a free Apify token is needed.

Use it when a task asks for CoinPaprika crypto prices, ranks, market caps, 24h volume or 24h change, or a CSV of crypto market rows for a dashboard, spreadsheet, database or agent workflow. The Actor fetches the current ticker feed (2,000 objects on December 17, 2026), applies `query` client-side to `name`, `symbol` and `coin_id`, and saves at most `maxResults` rows (default 3, schema maximum 1000). It does not return historical prices, OHLC candles, exchange lists, global market statistics, coin descriptions or images, and it does not search beyond the single feed response.

## Setup

1. Get an Apify API token from [Apify Console](https://console.apify.com/settings/integrations) and export it as `APIFY_TOKEN`.
2. Run the bundled starter from this repository:

```bash
python3 python/coinpaprika_market_cli.py --query bitcoin --max-results 3 --output coins.json --csv coins.csv
```

3. Or call the Actor directly:

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~coinpaprika-market-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.00605&memory=512" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query":"bitcoin","maxResults":3}'
```

4. Or use the Node.js client with the same flags:

```bash
node node/coinpaprika_market_cli.mjs --query bitcoin --max-results 3 --output coins.json --csv coins.csv
```

## Inputs

| Field | Type | Notes |
| --- | --- | --- |
| `query` | string | Optional case-insensitive substring filter on `name`, `symbol` or `coin_id` inside the fetched feed. Actor default and prefill is `bitcoin`; pass `--query ""` in the CLI to keep all coins. |
| `maxResults` | integer | 1 to 1000 records. Actor default and prefill is 3. |

The CLI also accepts `--max-charge`, `--timeout`, `--memory`, `--token`, `--output`, `--csv` and `--dry-run`.

## Output fields

| Field | Meaning |
| --- | --- |
| `coin_id` | CoinPaprika coin identifier, for example `btc-bitcoin`. |
| `name` | Coin name. |
| `symbol` | Ticker symbol, for example `BTC`. |
| `rank` | Market rank when available. |
| `circulating_supply` | Circulating supply when available, otherwise `null`. |
| `total_supply` | Total supply when available. |
| `max_supply` | Maximum supply; `0` can appear when the source has no fixed maximum. |
| `last_updated` | UTC timestamp when CoinPaprika refreshed the ticker. |
| `price_usd` | USD price from `quotes.USD.price`. |
| `volume_24h` | 24 hour USD volume from `quotes.USD.volume_24h`. |
| `market_cap_usd` | USD market cap from `quotes.USD.market_cap`. |
| `percent_change_24h` | 24 hour change as a percentage number. |
| `source` | Constant `CoinPaprika`. |
| `scraped_at` | UTC ISO timestamp when the Actor built the row. |
| `coinpaprika_url` | Link to `https://coinpaprika.com/coin/{coin_id}/`, or `null` when `coin_id` is empty. |
| `data_age_minutes` | Whole minutes from `last_updated` to `scraped_at`, clamped to 0, or `null` when timestamps are unusable. |
| `volume_market_cap_ratio` | `volume_24h / market_cap_usd` rounded to 6 decimals, or `null` when invalid. |
| `circulating_supply_pct` | `circulating_supply / max_supply * 100` rounded to 4 decimals, or `null` when invalid. |
| `records_returned` | Number of coin rows in the run, excluding the `no_results` sentinel. |
| `total_market_cap_usd` | Sum of `market_cap_usd` over returned rows. |
| `total_volume_24h_usd` | Sum of `volume_24h` over returned rows. |
| `top_rank` | Smallest numeric rank in the returned rows, or `null`. |
| `gainers_returned` | Rows with `percent_change_24h` greater than 0. |
| `losers_returned` | Rows with `percent_change_24h` less than 0. |

## Cost rule

The Free Apify plan charges $0.002 per result ($2.00 per 1,000 results) plus a $0.00005 Actor Start event. Gold plans pay $0.0016 per result ($1.60 per 1,000 from the Store page) and $0.00004 per start event; Diamond is $0.0014 per result. The starter computes `maxTotalChargeUsd` from `maxResults` and memory, sets `memory=512` so the start event is charged once, and prints the request with `--dry-run` before spending. Default `maxResults=3` caps at `$0.00605`; `maxResults=20` caps at `$0.04005`; `maxResults=1000` caps at `$2.00005`. Apify charges only for rows actually saved.

## Limits and data quirks

The upstream feed returned 2,000 tickers on December 17, 2026. The Actor does not paginate, so one run reads that single response. The query `bitcoin` matched 17 coins in the feed. When a run matches nothing, the Actor saves one `{"status": "no_results", "message": "The run finished and found no results for this input."}` row and still finishes SUCCEEDED; the starter removes that sentinel row and reports 0 coin records. BTC returned `circulating_supply: null` and WBTC returned `max_supply: 0`, so `circulating_supply_pct` is `null` for rows without usable supply values.

## Data rights

The Actor reads the official CoinPaprika API. CoinPaprika's [API plans](https://docs.coinpaprika.com/api-plans) mark the Free plan as personal use with 20,000 calls per month, commercial use inside a company requires a paid plan, and redistribution or sharing requires Enterprise. Check the [API FAQ](https://docs.coinpaprika.com/faq) and [Terms of Use](https://coinpaprika.com/terms) before commercial use or redistribution. Preserve `source` and `scraped_at` when republishing.

## Files

- `python/coinpaprika_market_cli.py` and `node/coinpaprika_market_cli.mjs`: zero-dependency CLIs with `--query`, `--dry-run`, `--output` and `--csv`
- `examples/sample-input.json` and `examples/sample-output.json`: real input and three rows from live run `S93KtZxGDIPmlbbdp`
- `docs/starter-research.md`: live pricing, adjacent listings, CoinPaprika data rights and verification notes
- `schema/`: input, dataset, output and actor snapshot JSON
- `llms.txt`: compact repository map
