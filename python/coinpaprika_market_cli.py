#!/usr/bin/env python3
"""Zero-dependency CLI starter for the CoinPaprika Market Scraper Apify Actor.

Usage:
    export APIFY_TOKEN="apify_api_..."
    python3 python/coinpaprika_market_cli.py
    python3 python/coinpaprika_market_cli.py --query bitcoin --max-results 5
    python3 python/coinpaprika_market_cli.py --query "" --max-results 20 --csv coins.csv
    python3 python/coinpaprika_market_cli.py --dry-run
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

ACTOR_ID = "benthepythondev~coinpaprika-market-scraper"
API_BASE = "https://api.apify.com/v2"
PRODUCT_URL = "https://apify.com/benthepythondev/coinpaprika-market-scraper"
TOKEN_URL = "https://console.apify.com/settings/integrations"
COIN_URL_BASE = "https://coinpaprika.com/coin"
DEFAULT_QUERY = "bitcoin"
DEFAULT_MAX_RESULTS = 3
MAX_RESULTS_LIMIT = 1000
START_EVENT_USD = 0.00005
RESULT_EVENT_USD = 0.002
DEFAULT_MEMORY_MB = 512

ACTOR_FIELDS = [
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
]

DERIVED_FIELDS = [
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
]

CSV_COLUMNS = ACTOR_FIELDS + DERIVED_FIELDS


def build_input(
    max_results: Any = DEFAULT_MAX_RESULTS, query: Any = DEFAULT_QUERY
) -> Dict[str, Any]:
    """Build the Actor input object, keeping only values the input schema accepts."""
    try:
        max_int = int(max_results)
    except (TypeError, ValueError):
        max_int = DEFAULT_MAX_RESULTS
    payload: Dict[str, Any] = {"maxResults": max(1, min(MAX_RESULTS_LIMIT, max_int))}
    text = "" if query is None else str(query).strip()
    if text:
        payload["query"] = text
    return payload


def estimate_cap(actor_input: Dict[str, Any], memory_mb: int = DEFAULT_MEMORY_MB) -> float:
    """Worst-case Free-plan charge: start events plus one result per allowed record."""
    results = max(0, int(actor_input.get("maxResults", 0) or 0))
    start_events = max(1, math.ceil(int(memory_mb) / 1024))
    return round(start_events * START_EVENT_USD + results * RESULT_EVENT_USD, 6)


def build_run_url(
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
    api_base: str = API_BASE,
) -> str:
    params: Dict[str, Any] = {}
    if max_charge_usd is not None:
        params["maxTotalChargeUsd"] = f"{float(max_charge_usd):.5f}"
    if timeout_secs is not None:
        params["timeout"] = int(timeout_secs)
    if memory_mb is not None:
        params["memory"] = int(memory_mb)
    query = f"?{urlencode(params)}" if params else ""
    return f"{api_base}/acts/{ACTOR_ID}/run-sync-get-dataset-items{query}"


def _parse_iso(value: Any) -> Optional[datetime]:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _number(value: Any) -> Optional[float]:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def data_age_minutes(last_updated: Any, scraped_at: Any) -> Optional[int]:
    updated = _parse_iso(last_updated)
    scraped = _parse_iso(scraped_at)
    if updated is None or scraped is None:
        return None
    seconds = (scraped - updated).total_seconds()
    return max(0, int(seconds // 60))


def coinpaprika_url(coin_id: Any) -> Optional[str]:
    if coin_id is None:
        return None
    text = str(coin_id).strip()
    if not text:
        return None
    return f"{COIN_URL_BASE}/{quote(text, safe='-_.~')}/"


def volume_to_market_cap(row: Dict[str, Any]) -> Optional[float]:
    volume = _number(row.get("volume_24h"))
    cap = _number(row.get("market_cap_usd"))
    if volume is None or cap is None or cap <= 0:
        return None
    return round(volume / cap, 6)


def circulating_supply_pct(row: Dict[str, Any]) -> Optional[float]:
    circulating = _number(row.get("circulating_supply"))
    max_supply = _number(row.get("max_supply"))
    if circulating is None or max_supply is None or max_supply <= 0:
        return None
    return round(circulating * 100.0 / max_supply, 4)


def _row_fields(row: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "coinpaprika_url": coinpaprika_url(row.get("coin_id")),
        "data_age_minutes": data_age_minutes(row.get("last_updated"), row.get("scraped_at")),
        "volume_market_cap_ratio": volume_to_market_cap(row),
        "circulating_supply_pct": circulating_supply_pct(row),
    }


def _money(value: float) -> Any:
    rounded = round(value, 2)
    return int(rounded) if rounded == int(rounded) else rounded


def run_stats(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    caps = [v for v in (_number(row.get("market_cap_usd")) for row in rows) if v is not None]
    volumes = [v for v in (_number(row.get("volume_24h")) for row in rows) if v is not None]
    ranks = [int(v) for v in (_number(row.get("rank")) for row in rows) if v is not None]
    changes = [
        v for v in (_number(row.get("percent_change_24h")) for row in rows) if v is not None
    ]
    return {
        "records_returned": len(rows),
        "total_market_cap_usd": _money(sum(caps)) if caps else 0,
        "total_volume_24h_usd": _money(sum(volumes)) if volumes else 0,
        "top_rank": min(ranks) if ranks else None,
        "gainers_returned": sum(1 for v in changes if v > 0),
        "losers_returned": sum(1 for v in changes if v < 0),
    }


def normalize_rows(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Keep every Actor field, drop the no_results sentinel row, and add derived fields."""
    normalized: List[Dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        # The Actor saves this sentinel row when a run matches nothing; it is not a coin.
        if row.get("status") == "no_results" and not row.get("coin_id"):
            continue
        normalized.append({**row, **_row_fields(row)})
    stats = run_stats(normalized)
    return [{**row, **stats} for row in normalized]


def normalize_row(row: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    rows = normalize_rows([row])
    return rows[0] if rows else None


def flatten_row(row: Dict[str, Any]) -> Dict[str, Any]:
    return {column: row.get(column) for column in CSV_COLUMNS}


def write_csv(rows: List[Dict[str, Any]], path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow(flatten_row(row))


def fetch(
    actor_input: Dict[str, Any],
    token: str,
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
) -> List[Dict[str, Any]]:
    url = build_run_url(
        max_charge_usd=max_charge_usd,
        timeout_secs=timeout_secs,
        memory_mb=memory_mb,
    )
    body = json.dumps(actor_input).encode("utf-8")
    request = Request(
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "starter-coinpaprika-market-scraper/1.0",
        },
    )
    try:
        with urlopen(request, timeout=900) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(f"Apify API returned HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not reach the Apify API: {exc.reason}") from exc
    if not isinstance(payload, list):
        raise RuntimeError(f"Unexpected response from the Apify API: {str(payload)[:500]}")
    return payload


def summarize(rows: List[Dict[str, Any]]) -> str:
    if not rows:
        return "0 coin records returned"
    stats = run_stats(rows)
    summary = (
        f"{stats['records_returned']} coin record(s), "
        f"{stats['gainers_returned']} up, "
        f"{stats['losers_returned']} down"
    )
    if stats["top_rank"] is not None:
        summary += f", top rank #{stats['top_rank']}"
    return summary


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Look up CoinPaprika crypto prices and market caps with the CoinPaprika Market Scraper Apify Actor.",
        epilog=f"Actor page: {PRODUCT_URL}",
    )
    parser.add_argument(
        "--query",
        default=DEFAULT_QUERY,
        help='Coin name, symbol or id substring (default "bitcoin"; pass "" for unfiltered top coins)',
    )
    parser.add_argument(
        "--max-results",
        type=int,
        default=DEFAULT_MAX_RESULTS,
        help="Maximum records saved by the Actor, 1-1000 (default 3)",
    )
    parser.add_argument(
        "--max-charge",
        type=float,
        default=None,
        help="Apify maxTotalChargeUsd cap; defaults to the computed worst case",
    )
    parser.add_argument("--timeout", type=int, default=None, help="Apify run timeout in seconds")
    parser.add_argument(
        "--memory",
        type=int,
        default=DEFAULT_MEMORY_MB,
        help="Apify run memory in MB (default 512)",
    )
    parser.add_argument(
        "--token",
        default=None,
        help="Apify token (default: APIFY_TOKEN environment variable)",
    )
    parser.add_argument("--output", default=None, help="Write the full JSON rows to this file")
    parser.add_argument("--csv", dest="csv_path", default=None, help="Write a flat CSV to this file")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the request without calling Apify",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    if args.memory < 128:
        print("Input error: --memory must be at least 128", file=sys.stderr)
        return 2
    payload = build_input(max_results=args.max_results, query=args.query)
    computed_cap = estimate_cap(payload, args.memory)
    cap = args.max_charge if args.max_charge is not None else computed_cap
    if cap <= 0:
        print("Input error: --max-charge must be greater than 0", file=sys.stderr)
        return 2
    url = build_run_url(max_charge_usd=cap, timeout_secs=args.timeout, memory_mb=args.memory)
    if args.dry_run:
        print(
            json.dumps(
                {
                    "url": url,
                    "input": payload,
                    "max_total_charge_usd": cap,
                    "estimated_max_charge_usd": computed_cap,
                },
                indent=2,
            )
        )
        return 0
    token = args.token or os.environ.get("APIFY_TOKEN", "")
    if not token:
        print(
            f"Missing APIFY_TOKEN. Get a free token at {TOKEN_URL} and export APIFY_TOKEN.",
            file=sys.stderr,
        )
        return 2
    try:
        rows = fetch(
            payload,
            token,
            max_charge_usd=cap,
            timeout_secs=args.timeout,
            memory_mb=args.memory,
        )
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    normalized = normalize_rows(rows)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            json.dump(normalized, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
    if args.csv_path:
        write_csv(normalized, args.csv_path)
    if args.output or args.csv_path:
        print(summarize(normalized), file=sys.stderr)
        if args.output:
            print(f"JSON: {args.output}", file=sys.stderr)
        if args.csv_path:
            print(f"CSV: {args.csv_path}", file=sys.stderr)
    else:
        print(json.dumps(normalized, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
