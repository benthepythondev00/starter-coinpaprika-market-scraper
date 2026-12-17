#!/usr/bin/env node
// Zero-dependency CLI starter for the CoinPaprika Market Scraper Apify Actor.
//
// Usage:
//   export APIFY_TOKEN="apify_api_..."
//   node node/coinpaprika_market_cli.mjs
//   node node/coinpaprika_market_cli.mjs --query bitcoin --max-results 5
//   node node/coinpaprika_market_cli.mjs --query "" --max-results 20 --csv coins.csv
//   node node/coinpaprika_market_cli.mjs --dry-run

import { writeFileSync } from "node:fs";

const ACTOR_ID = "benthepythondev~coinpaprika-market-scraper";
const API_BASE = "https://api.apify.com/v2";
const PRODUCT_URL = "https://apify.com/benthepythondev/coinpaprika-market-scraper";
const TOKEN_URL = "https://console.apify.com/settings/integrations";
const COIN_URL_BASE = "https://coinpaprika.com/coin";
const DEFAULT_QUERY = "bitcoin";
const DEFAULT_MAX_RESULTS = 3;
const MAX_RESULTS_LIMIT = 1000;
const START_EVENT_USD = 0.00005;
const RESULT_EVENT_USD = 0.002;
const DEFAULT_MEMORY_MB = 512;

const ACTOR_FIELDS = [
  "coin_id",
  "name",
  "symbol",
  "rank",
  "circulating_supply",
  "total_supply",
  "max_supply",
  "last_updated",
  "price_usd",
  "volume_24h",
  "market_cap_usd",
  "percent_change_24h",
  "source",
  "scraped_at",
];

const DERIVED_FIELDS = [
  "coinpaprika_url",
  "data_age_minutes",
  "volume_market_cap_ratio",
  "circulating_supply_pct",
  "records_returned",
  "total_market_cap_usd",
  "total_volume_24h_usd",
  "top_rank",
  "gainers_returned",
  "losers_returned",
];

const CSV_COLUMNS = [...ACTOR_FIELDS, ...DERIVED_FIELDS];

function buildInput(maxResults = DEFAULT_MAX_RESULTS, query = DEFAULT_QUERY) {
  let maxInt = Number.parseInt(String(maxResults), 10);
  if (Number.isNaN(maxInt)) maxInt = DEFAULT_MAX_RESULTS;
  const clamped = Math.max(1, Math.min(MAX_RESULTS_LIMIT, maxInt));
  const payload = { maxResults: clamped };
  const text = query === null || query === undefined ? "" : String(query).trim();
  if (text) payload.query = text;
  return payload;
}

function estimateCap(actorInput, memoryMb = DEFAULT_MEMORY_MB) {
  const results = Math.max(0, Number.parseInt(String(actorInput.maxResults ?? 0), 10) || 0);
  const startEvents = Math.max(1, Math.ceil(Number(memoryMb) / 1024));
  return Number((startEvents * START_EVENT_USD + results * RESULT_EVENT_USD).toFixed(6));
}

function buildRunUrl(maxChargeUsd = null, timeoutSecs = null, memoryMb = null, apiBase = API_BASE) {
  const params = new URLSearchParams();
  if (maxChargeUsd !== null) params.set("maxTotalChargeUsd", Number(maxChargeUsd).toFixed(5));
  if (timeoutSecs !== null) params.set("timeout", String(Number.parseInt(timeoutSecs, 10)));
  if (memoryMb !== null) params.set("memory", String(Number.parseInt(memoryMb, 10)));
  const query = params.toString();
  return `${apiBase}/acts/${ACTOR_ID}/run-sync-get-dataset-items${query ? `?${query}` : ""}`;
}

function parseIso(value) {
  if (value === null || value === undefined) return null;
  const text = String(value).trim();
  if (!text) return null;
  const millis = Date.parse(text);
  return Number.isNaN(millis) ? null : millis;
}

function numberOrNull(value) {
  if (value === null || value === undefined || typeof value === "boolean") return null;
  if (typeof value === "number") return Number.isFinite(value) ? value : null;
  const text = String(value).trim();
  if (!text) return null;
  const parsed = Number(text);
  return Number.isFinite(parsed) ? parsed : null;
}

function dataAgeMinutes(lastUpdated, scrapedAt) {
  const updated = parseIso(lastUpdated);
  const scraped = parseIso(scrapedAt);
  if (updated === null || scraped === null) return null;
  return Math.max(0, Math.floor((scraped - updated) / 60000));
}

function coinpaprikaUrl(coinId) {
  if (coinId === null || coinId === undefined) return null;
  const text = String(coinId).trim();
  if (!text) return null;
  return `${COIN_URL_BASE}/${encodeURIComponent(text)}/`;
}

function volumeToMarketCap(row) {
  const volume = numberOrNull(row.volume_24h);
  const cap = numberOrNull(row.market_cap_usd);
  if (volume === null || cap === null || cap <= 0) return null;
  return Number((volume / cap).toFixed(6));
}

function circulatingSupplyPct(row) {
  const circulating = numberOrNull(row.circulating_supply);
  const maxSupply = numberOrNull(row.max_supply);
  if (circulating === null || maxSupply === null || maxSupply <= 0) return null;
  return Number(((circulating * 100) / maxSupply).toFixed(4));
}

function rowFields(row) {
  return {
    coinpaprika_url: coinpaprikaUrl(row.coin_id),
    data_age_minutes: dataAgeMinutes(row.last_updated, row.scraped_at),
    volume_market_cap_ratio: volumeToMarketCap(row),
    circulating_supply_pct: circulatingSupplyPct(row),
  };
}

function runStats(rows) {
  const caps = rows.map((row) => numberOrNull(row.market_cap_usd)).filter((v) => v !== null);
  const volumes = rows.map((row) => numberOrNull(row.volume_24h)).filter((v) => v !== null);
  const ranks = rows.map((row) => numberOrNull(row.rank)).filter((v) => v !== null);
  const changes = rows
    .map((row) => numberOrNull(row.percent_change_24h))
    .filter((v) => v !== null);
  return {
    records_returned: rows.length,
    total_market_cap_usd: caps.length
      ? Number(caps.reduce((sum, value) => sum + value, 0).toFixed(2))
      : 0,
    total_volume_24h_usd: volumes.length
      ? Number(volumes.reduce((sum, value) => sum + value, 0).toFixed(2))
      : 0,
    top_rank: ranks.length ? Math.trunc(Math.min(...ranks)) : null,
    gainers_returned: changes.filter((value) => value > 0).length,
    losers_returned: changes.filter((value) => value < 0).length,
  };
}

function normalizeRows(rows) {
  const normalized = [];
  for (const row of rows) {
    if (row === null || typeof row !== "object" || Array.isArray(row)) continue;
    // The Actor saves this sentinel row when a run matches nothing; it is not a coin.
    if (row.status === "no_results" && !row.coin_id) continue;
    normalized.push({ ...row, ...rowFields(row) });
  }
  const stats = runStats(normalized);
  return normalized.map((row) => ({ ...row, ...stats }));
}

function csvValue(value) {
  if (value === null || value === undefined) return "";
  const text = String(value);
  if (/[",\r\n]/.test(text)) return `"${text.replaceAll('"', '""')}"`;
  return text;
}

function writeCsv(rows, path) {
  const lines = [CSV_COLUMNS.join(",")];
  for (const row of rows) {
    lines.push(CSV_COLUMNS.map((column) => csvValue(row[column])).join(","));
  }
  writeFileSync(path, `${lines.join("\n")}\n`, "utf8");
}

function summarize(rows) {
  if (!rows.length) return "0 coin records returned";
  const stats = runStats(rows);
  let summary =
    `${stats.records_returned} coin record(s), ` +
    `${stats.gainers_returned} up, ` +
    `${stats.losers_returned} down`;
  if (stats.top_rank !== null) summary += `, top rank #${stats.top_rank}`;
  return summary;
}

function parseArgs(argv) {
  const args = {
    query: DEFAULT_QUERY,
    maxResults: DEFAULT_MAX_RESULTS,
    maxCharge: null,
    timeout: null,
    memory: DEFAULT_MEMORY_MB,
    token: null,
    output: null,
    csvPath: null,
    dryRun: false,
  };
  const valueFlags = new Map([
    ["--query", "query"],
    ["--max-results", "maxResults"],
    ["--max-charge", "maxCharge"],
    ["--timeout", "timeout"],
    ["--memory", "memory"],
    ["--token", "token"],
    ["--output", "output"],
    ["--csv", "csvPath"],
  ]);
  for (let i = 0; i < argv.length; i += 1) {
    const item = argv[i];
    if (item === "--dry-run") {
      args.dryRun = true;
      continue;
    }
    if (item === "--help" || item === "-h") {
      printHelp();
      process.exit(0);
    }
    if (!valueFlags.has(item)) {
      fail(`unknown option ${item}`);
    }
    const key = valueFlags.get(item);
    i += 1;
    if (i >= argv.length) fail(`${item} requires a value`);
    const raw = argv[i];
    if (["maxResults", "timeout", "memory"].includes(key)) {
      if (!/^-?\d+$/.test(raw)) fail(`${item} requires an integer`);
      args[key] = Number.parseInt(raw, 10);
    } else if (key === "maxCharge") {
      const num = Number(raw);
      if (!Number.isFinite(num)) fail(`${item} requires a number`);
      args[key] = num;
    } else {
      args[key] = raw;
    }
  }
  return args;
}

function printHelp() {
  console.log(
    [
      "Look up CoinPaprika crypto prices and market caps with the CoinPaprika Market Scraper Apify Actor.",
      "",
      "Options:",
      '  --query TEXT         Coin name, symbol or id substring (default "bitcoin"; pass "" for unfiltered top coins)',
      "  --max-results N      Maximum records saved by the Actor, 1-1000 (default 3)",
      "  --max-charge USD     Apify maxTotalChargeUsd cap; defaults to the computed worst case",
      "  --timeout SECS       Apify run timeout in seconds",
      "  --memory MB          Apify run memory in MB (default 512)",
      "  --token TOKEN        Apify token (default: APIFY_TOKEN environment variable)",
      "  --output FILE        Write the full JSON rows to this file",
      "  --csv FILE           Write a flat CSV to this file",
      "  --dry-run            Print the request without calling Apify",
      "",
      `Actor page: ${PRODUCT_URL}`,
    ].join("\n"),
  );
}

function fail(message) {
  console.error(`Input error: ${message}`);
  process.exit(2);
}

async function fetchRows(actorInput, token, maxChargeUsd, timeoutSecs, memoryMb) {
  const url = buildRunUrl(maxChargeUsd, timeoutSecs, memoryMb);
  let response;
  try {
    response = await fetch(url, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
        "User-Agent": "starter-coinpaprika-market-scraper/1.0",
      },
      body: JSON.stringify(actorInput),
    });
  } catch (error) {
    throw new Error(`Could not reach the Apify API: ${error.message}`);
  }
  const text = await response.text();
  if (!response.ok) {
    throw new Error(`Apify API returned HTTP ${response.status}: ${text.slice(0, 500)}`);
  }
  let payload;
  try {
    payload = JSON.parse(text);
  } catch (error) {
    throw new Error(`Unexpected response from the Apify API: ${text.slice(0, 500)}`);
  }
  if (!Array.isArray(payload)) {
    throw new Error(`Unexpected response from the Apify API: ${text.slice(0, 500)}`);
  }
  return payload;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.memory < 128) fail("--memory must be at least 128");
  const payload = buildInput(args.maxResults, args.query);
  const computedCap = estimateCap(payload, args.memory);
  const cap = args.maxCharge !== null ? args.maxCharge : computedCap;
  if (!(cap > 0)) fail("--max-charge must be greater than 0");
  const url = buildRunUrl(cap, args.timeout, args.memory);
  if (args.dryRun) {
    console.log(
      JSON.stringify(
        {
          url,
          input: payload,
          max_total_charge_usd: cap,
          estimated_max_charge_usd: computedCap,
        },
        null,
        2,
      ),
    );
    return;
  }
  const token = args.token || process.env.APIFY_TOKEN || "";
  if (!token) {
    console.error(
      `Missing APIFY_TOKEN. Get a free token at ${TOKEN_URL} and export APIFY_TOKEN.`,
    );
    process.exit(2);
  }
  let rows;
  try {
    rows = await fetchRows(payload, token, cap, args.timeout, args.memory);
  } catch (error) {
    console.error(error.message);
    process.exit(1);
  }
  const normalized = normalizeRows(rows);
  if (args.output) {
    writeFileSync(args.output, `${JSON.stringify(normalized, null, 2)}\n`, "utf8");
  }
  if (args.csvPath) {
    writeCsv(normalized, args.csvPath);
  }
  if (args.output || args.csvPath) {
    console.error(summarize(normalized));
    if (args.output) console.error(`JSON: ${args.output}`);
    if (args.csvPath) console.error(`CSV: ${args.csvPath}`);
  } else {
    console.log(JSON.stringify(normalized, null, 2));
  }
}

await main();
