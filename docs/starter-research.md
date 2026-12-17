# CoinPaprika Market Scraper starter: research and verification notes

Checked on 2026-12-17 against the live Apify API, the live Actor build, the Actor source, the public CoinPaprika ticker API, CoinPaprika API documentation and live Actor runs.

## Product facts

- Actor: `benthepythondev/coinpaprika-market-scraper` (id `ktTTOfmkb6Sw1bcaS`), page https://apify.com/benthepythondev/coinpaprika-market-scraper
- Live title: "CoinPaprika Market Scraper - Crypto Prices and Caps"
- Actor stats from the live API on 2026-12-17: 139 total runs including the two verification runs of this job, 1 total user, 0 monthly users, 29 of 29 public runs succeeded in the last 30 days, no ratings or written reviews, 0 bookmarks
- Created 2026-07-16, last modified 2026-11-24; builds are `1.0.1` (`ML7jNtLx0qhT1bQmK`, finished 2026-07-16T15:15:40.417Z) and `1.0.2` (`TveJkIKkbOLRHJUF4`, finished 2026-11-24T00:17:21.353Z), both SUCCEEDED
- Default run options on the Actor: build `latest`, timeout 300 seconds, memory 512 MB (the starter pins `memory=512` so the start event is charged once)
- Input schema: `query` (string, default and prefill `bitcoin`) and `maxResults` (integer 1 to 1000, default and prefill 3)
- Output: one row per matched ticker with `coin_id`, `name`, `symbol`, `rank`, `circulating_supply`, `total_supply`, `max_supply`, `last_updated`, `price_usd`, `volume_24h`, `market_cap_usd`, `percent_change_24h`, `source` and `scraped_at`
- Live sample run used for example rows: run `S93KtZxGDIPmlbbdp`, dataset `h9U8FAZpCqs6NSErN`, started 2026-12-17T00:28:36.556Z, finished 2026-12-17T00:28:40.320Z, build 1.0.2, SUCCEEDED, 3 rows for `{"query":"bitcoin","maxResults":3}`, usage $0.000171
- Live no-match run: run `6z7IyqbKBLb2fAg9h`, dataset `oJhgPvuiaKzDn9Dmz`, started 2026-12-17T00:28:41.739Z, finished 2026-12-17T00:28:43.947Z, build 1.0.2, SUCCEEDED, 1 sentinel row for `{"query":"zzzno-such-coin-xyz","maxResults":3}`, usage $0.000118

### Live pricing (pay per event, per plan)

| Event | Free | Bronze | Silver | Gold | Platinum | Diamond |
| --- | --- | --- | --- | --- | --- | --- |
| `apify-actor-start` | $0.00005 | $0.000045 | $0.0000425 | $0.00004 | $0.0000375 | $0.000035 |
| `apify-default-dataset-item` | $0.002 | $0.0018 | $0.0017 | $0.0016 | $0.0015 | $0.0014 |

The Free plan price is $2.00 per 1,000 results. The Store page lists "from $1.60 / 1,000 results", which is the Gold plan rate. The Diamond plan rate is $1.40 per 1,000 results. The start event is charged once per GB of memory, minimum one event. The pricing started on 2026-07-16 and plan tiers were added on 2026-08-02.

## Source behavior verified from coinpaprika-market-scraper/apify-actor/src/main.py

- Validates `maxResults` as an integer clamped to 1 to 1000 (default 3) and reads `query` from the input for the client-side filter.
- Sends a GET request to `https://api.coinpaprika.com/v1/tickers` with `quotes=USD`, a 90 second timeout, a descriptive User-Agent and redirects enabled.
- Retries transient timeouts, 408, 425, 429, 500, 502, 503 and 504 responses up to 4 attempts with linear backoff (2, 4 and 6 seconds). A missing response after retries raises `RuntimeError` and fails the run.
- Maps 12 source paths into output fields: `id` to `coin_id`, `name`, `symbol`, `rank`, `circulating_supply`, `total_supply`, `max_supply`, `last_updated`, `quotes.USD.price` to `price_usd`, `quotes.USD.volume_24h` to `volume_24h`, `quotes.USD.market_cap` to `market_cap_usd`, and `quotes.USD.percent_change_24h` to `percent_change_24h`.
- Adds `source` (`CoinPaprika`) and `scraped_at` (UTC ISO timestamp), then applies `query` client-side against `name`, `symbol` and `id` with a case-insensitive substring match before slicing to `maxResults`.
- When the feed answers but no row matches, saves one sentinel row `{"status":"no_results","message":"The run finished and found no results for this input."}` and finishes SUCCEEDED.
- Uses no proxy, no upstream key, no CoinPaprika account and no pagination. It does not fetch coin profiles, historical data, exchanges or global statistics.

## Live upstream probes (2026-12-17)

- `https://api.coinpaprika.com/v1/tickers?quotes=USD` answered HTTP 200 with `application/json`, about 1.69 MB and 2,000 ticker objects.
- The first ticker was `btc-bitcoin` with rank 1, `circulating_supply: null`, `total_supply: 20124391`, `max_supply: 21000000`, `last_updated: 2026-12-17T00:23:05Z`, price $43,911.29, 24h volume about $18.15B, market cap about $883.69B and 24h change -1.71% at the probe time.
- A client-side filter for `bitcoin` across `name`, `symbol` and `id` returned 17 matches in the probe, led by Bitcoin, Wrapped Bitcoin, Bitcoin Cash, Bitcoin SV, Bitcoin Avalanche Bridged, Dog (Bitcoin), Fractal Bitcoin and HarryPotterObamaSonic10Inu. The live Actor run `S93KtZxGDIPmlbbdp` returned the first 3 matches for `{"query":"bitcoin","maxResults":3}`.
- Wrapped Bitcoin returned `max_supply: 0` and BTC returned `circulating_supply: null` in the live run, so supply-based derived fields are `null` for those rows.
- `https://api.coinpaprika.com/` redirects to `https://docs.coinpaprika.com/` (HTTP 200). `https://coinpaprika.com/coin/btc-bitcoin/` answered HTTP 200; `https://coinpaprika.com/terms` answered HTTP 200.
- `https://docs.coinpaprika.com/api-plans` answered HTTP 200 and lists: Free $0/mo, 20,000 calls per month, personal use, 2,000 assets; commercial use inside the customer's company is marked for paid plans; redistribution is Enterprise only. `https://docs.coinpaprika.com/faq` answered HTTP 200 and states a global limit of 10 requests/second per IP, 20,000 calls per month on Free, commercial use inside a company on paid packages, and redistribution or sharing only on Enterprise.

## Adjacent and competing Store listings (Apify Store API, 2026-12-17)

The Store search for `coinpaprika` returned 13 CoinPaprika listings, including 7 owned by benthepythondev, and the broader searches for `crypto prices`, `cryptocurrency market data` and `coingecko` returned CoinGecko, CoinMarketCap and DexScreener listings. Direct CoinPaprika listings are small: each had 0 to 2 monthly users. Our Actor had 1 total user and 0 monthly users, so discovery and first-run clarity are the main gaps.

| Actor | Price on Free plan | Users (total / 30d) | Rating | Notes |
| --- | --- | --- | --- | --- |
| https://apify.com/publicmoney/coinpaprika-scraper | $0.00005 start plus $0.002 per record ($2.00 per 1,000; Gold $0.001) | 5 / 0 | 5.0 from 1 rating, no written review | CoinPaprika API Scraper with nine change windows and all-time high fields; 222 total runs |
| https://apify.com/hichemdev/coinpaprika-crypto-scraper | $0.001 start plus $0.001 per coin | 3 / 2 | No ratings | CoinPaprika prices, market cap, volume, 24h/7d/30d change, ATH and supply; no API key; 120 total runs |
| https://apify.com/hipersoft/coinpaprika-scraper | $0.00005 start plus $0.001 per coin (Gold $0.0005) | 2 / 1 | No ratings | Bulk CoinPaprika market data with lookup and coin profiles; 100 total runs |
| https://apify.com/fortuitous_pirate/coinpaprika-scraper | $0.005 start plus $0.01 per result ($10.00 per 1,000) | 2 / 1 | No ratings | CoinPaprika prices, market caps, volume, ATH and metadata; 171 total runs |
| https://apify.com/gio21/coinpaprika-scraper | $0.00005 start plus $0.003 per record | 2 / 0 | No ratings | Coins, global market and exchanges from CoinPaprika; 194 total runs |
| https://apify.com/makework36/coingecko-scraper | $0.00005 start plus $0.003 per result | 24 / 4 | No ratings | CoinGecko markets, trending, global stats and coin details; 541 total runs |
| https://apify.com/louisdeconinck/coinmarketcap-crypto-scraper | $0.0018 per result | 329 / 4 | 5.0 from 2 reviews | CoinMarketCap listings; 1,330 total runs |
| https://apify.com/benthepythondev/coinpaprika-market-scraper | $0.00005 start plus $0.002 per result ($2.00 per 1,000; Gold $0.0016) | 1 / 0 | No ratings | This Actor: 14 output fields, client-side query filter and one no-match sentinel row; 139 total runs including this job's verification runs |

The Store API does not return written review text for these listings. CoinPaprika direct competitors are priced between $0.001 and $0.01 per coin on Free, so our $0.002 per result is in the middle of the direct field and cheaper than the CoinGecko and CoinMarketCap substitutes checked above.

## Voice of the customer and market context

- Yahoo Finance Scraper review (5.0 from 1 review): "Great tool, lot's of data, responsible dev" by robust_locust, 3 months ago, https://apify.com/memo23/yahoo-finance-scraper/reviews
- CoinMarketCap Scraper review (5.0 from 2 reviews): "API integration was silky smooth." by brawny_trend, 4 months ago, https://apify.com/shahidirfan/coinmarketcap-scraper/reviews
- Apify buyer preferences recorded in the engine playbook: buyers value clean data, per-run spending caps and easy API or workflow use, and dislike costs that climb at scale and runs without a cost estimate (https://www.trustpilot.com/review/apify.com?page=3).

The starter answers these signals with a computed `maxTotalChargeUsd` cap, a `--dry-run` preview, zero-dependency CLIs, derived join and freshness fields, explicit sentinel handling and a plain statement that the Actor reads one ticker feed without pagination. Exact category revenue and conversion rates are not public, so this research makes no revenue claim.

## Data rights and attribution

- The Actor calls the official public CoinPaprika API at `https://api.coinpaprika.com/v1/tickers?quotes=USD` without a key. It does not scrape the CoinPaprika website, bypass authentication or copy a competitor implementation.
- CoinPaprika's API plans page marks Free as personal use with 20,000 calls per month and 2,000 assets; commercial use inside the customer's company is listed for paid plans; redistribution or sharing is listed only for Enterprise.
- CoinPaprika's API FAQ says the same: commercial use inside a company is allowed on paid packages, and only Enterprise allows redistribution or sharing, which requires a dedicated contract. It also states a global limit of 10 requests/second per IP and HTTP 429 or 402 when limits are reached.
- CoinPaprika's Terms of Use at https://coinpaprika.com/terms restrict copying, scraping, crawling or redistributing site content outside the service terms. The API plans and FAQ define the permitted API usage.
- Every row preserves `source` and `scraped_at`. The starter links only to Apify pages, Apify API documentation, CoinPaprika documentation and CoinPaprika pages. It copies no competitor code, branding, listing text or review content into the package.
- The Actor package metadata paths in `.actor/actor.json` were changed from `./Dockerfile` and `./README.md` to `../Dockerfile` and `../README.md` so apify-cli 1.15 accepts the package layout. The Actor source and Store listing text were not changed.

## Why a starter for this actor

- No public starter repository existed for this actor: `gh api repos/benthepythondev00/starter-coinpaprika-market-scraper` returned 404 on 2026-12-17, and no `coinpaprika-market-scraper` starter directory existed under `_marketing/ecosystem/`.
- The Actor had 0 monthly users and 1 total user while 29 of 29 public runs succeeded in the last 30 days. Direct CoinPaprika listings also had 0 to 2 monthly users, so the gap is discovery and a clear first run rather than reliability.
- The default input returns 3 of 17 Bitcoin-related matches from a 2,000-ticker feed. The starter makes the query and maxResults behavior explicit, shows `--query ""` for unfiltered rows, adds a cost cap preview and removes the `no_results` sentinel row before callers see it.
- The Actor returns 14 ticker fields. The starter adds `coinpaprika_url`, `data_age_minutes`, `volume_market_cap_ratio`, `circulating_supply_pct` and run-level totals so joins, freshness checks and spreadsheet exports need less glue code.

## What the starter adds beyond the raw Actor

| Field | Rule |
| --- | --- |
| `coinpaprika_url` | `https://coinpaprika.com/coin/{coin_id}/` when `coin_id` is non-empty; `null` otherwise |
| `data_age_minutes` | Whole minutes from `last_updated` to `scraped_at`, clamped to 0, or `null` when either timestamp is missing or invalid |
| `volume_market_cap_ratio` | `volume_24h / market_cap_usd` rounded to 6 decimals, or `null` when either value is invalid or the market cap is not positive |
| `circulating_supply_pct` | `circulating_supply / max_supply * 100` rounded to 4 decimals, or `null` when either value is invalid or `max_supply` is not positive |
| `records_returned` | Number of coin rows in the run, excluding the `no_results` sentinel |
| `total_market_cap_usd` | Sum of `market_cap_usd` across returned coin rows |
| `total_volume_24h_usd` | Sum of `volume_24h` across returned coin rows |
| `top_rank` | Smallest numeric `rank` in returned rows, or `null` when none is numeric |
| `gainers_returned` | Rows with `percent_change_24h` greater than 0 |
| `losers_returned` | Rows with `percent_change_24h` less than 0 |

The CLIs also clamp `maxResults` to 1 to 1000, default `query` to `bitcoin`, accept a trimmed query and an empty query, compute the Free-plan worst-case `maxTotalChargeUsd` from `maxResults` and memory, set `memory=512` so the start event is one event, support JSON and CSV output and print the exact request with `--dry-run` without reading `APIFY_TOKEN`.

## Verified commands

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
python3 python/coinpaprika_market_cli.py --query bitcoin --max-results 3 --dry-run
node node/coinpaprika_market_cli.mjs --query bitcoin --max-results 20 --dry-run
```

## Sources

- https://apify.com/benthepythondev/coinpaprika-market-scraper
- https://api.apify.com/v2/acts/ktTTOfmkb6Sw1bcaS
- https://apify.com/benthepythondev/coinpaprika-market-scraper.md
- https://apify.com/benthepythondev/coinpaprika-market-scraper/api/openapi
- https://api.coinpaprika.com/v1/tickers?quotes=USD
- https://docs.coinpaprika.com/api-plans
- https://docs.coinpaprika.com/faq
- https://coinpaprika.com/terms
- https://coinpaprika.com/coin/btc-bitcoin/
- https://apify.com/publicmoney/coinpaprika-scraper
- https://apify.com/hichemdev/coinpaprika-crypto-scraper
- https://apify.com/hipersoft/coinpaprika-scraper
- https://apify.com/fortuitous_pirate/coinpaprika-scraper
- https://apify.com/gio21/coinpaprika-scraper
- https://apify.com/makework36/coingecko-scraper
- https://apify.com/louisdeconinck/coinmarketcap-crypto-scraper
- https://apify.com/memo23/yahoo-finance-scraper/reviews
- https://apify.com/shahidirfan/coinmarketcap-scraper/reviews
- https://www.trustpilot.com/review/apify.com?page=3
- https://docs.apify.com/platform/actors/monetize/pay-per-event
