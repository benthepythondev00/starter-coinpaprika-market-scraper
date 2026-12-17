import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

import coinpaprika_market_cli  # noqa: E402

RAW_ROWS = [
    {
        "coin_id": "btc-bitcoin",
        "name": "Bitcoin",
        "symbol": "BTC",
        "rank": 1,
        "circulating_supply": None,
        "total_supply": 20124391,
        "max_supply": 21000000,
        "last_updated": "2026-12-17T00:28:05Z",
        "price_usd": 43868.023450667,
        "volume_24h": 18129287114.47974,
        "market_cap_usd": 882817256318,
        "percent_change_24h": -1.5399999618530273,
        "source": "CoinPaprika",
        "scraped_at": "2026-12-17T00:28:39.920607+00:00",
    },
    {
        "coin_id": "wbtc-wrapped-bitcoin",
        "name": "Wrapped Bitcoin",
        "symbol": "WBTC",
        "rank": 20,
        "circulating_supply": None,
        "total_supply": 117481,
        "max_supply": 0,
        "last_updated": "2026-12-17T00:28:05Z",
        "price_usd": 43915.50288372795,
        "volume_24h": 205015558.868548,
        "market_cap_usd": 5159237194,
        "percent_change_24h": -1.4600000381469727,
        "source": "CoinPaprika",
        "scraped_at": "2026-12-17T00:28:39.920719+00:00",
    },
    {
        "coin_id": "bch-bitcoin-cash",
        "name": "Bitcoin Cash",
        "symbol": "BCH",
        "rank": 26,
        "circulating_supply": None,
        "total_supply": 20064144,
        "max_supply": 21000000,
        "last_updated": "2026-12-17T00:28:05Z",
        "price_usd": 175.69604147266975,
        "volume_24h": 78949310.07692477,
        "market_cap_usd": 3528520116,
        "percent_change_24h": -2.0999999046325684,
        "source": "CoinPaprika",
        "scraped_at": "2026-12-17T00:28:39.920754+00:00",
    },
]

INCOMPLETE_ROW = {
    "coin_id": "",
    "name": "Draft coin",
    "symbol": "",
    "rank": "not-a-rank",
    "circulating_supply": "",
    "total_supply": None,
    "max_supply": -1,
    "last_updated": "",
    "price_usd": None,
    "volume_24h": "not-a-number",
    "market_cap_usd": 0,
    "percent_change_24h": None,
    "source": "CoinPaprika",
    "scraped_at": "not-a-date",
}


class CoinPaprikaMarketStarterTests(unittest.TestCase):
    def test_build_input_defaults_and_clamping(self) -> None:
        self.assertEqual(
            coinpaprika_market_cli.build_input(),
            {"maxResults": 3, "query": "bitcoin"},
        )
        self.assertEqual(coinpaprika_market_cli.build_input(5000), {"maxResults": 1000, "query": "bitcoin"})
        self.assertEqual(coinpaprika_market_cli.build_input(0), {"maxResults": 1, "query": "bitcoin"})
        self.assertEqual(coinpaprika_market_cli.build_input("-4"), {"maxResults": 1, "query": "bitcoin"})
        self.assertEqual(coinpaprika_market_cli.build_input("20"), {"maxResults": 20, "query": "bitcoin"})
        self.assertEqual(
            coinpaprika_market_cli.build_input("not-a-number"), {"maxResults": 3, "query": "bitcoin"}
        )
        self.assertEqual(coinpaprika_market_cli.build_input(None), {"maxResults": 3, "query": "bitcoin"})
        self.assertEqual(
            coinpaprika_market_cli.build_input(5, "  bitcoin  "),
            {"maxResults": 5, "query": "bitcoin"},
        )
        self.assertEqual(coinpaprika_market_cli.build_input(5, ""), {"maxResults": 5})
        self.assertEqual(coinpaprika_market_cli.build_input(5, "   "), {"maxResults": 5})
        self.assertEqual(coinpaprika_market_cli.build_input(5, None), {"maxResults": 5})

    def test_estimate_cap_and_run_url(self) -> None:
        payload = coinpaprika_market_cli.build_input(max_results=3)
        self.assertAlmostEqual(coinpaprika_market_cli.estimate_cap(payload), 0.00605, places=6)
        one = coinpaprika_market_cli.build_input(max_results=1)
        self.assertAlmostEqual(coinpaprika_market_cli.estimate_cap(one), 0.00205, places=6)
        twenty = coinpaprika_market_cli.build_input(max_results=20)
        self.assertAlmostEqual(coinpaprika_market_cli.estimate_cap(twenty), 0.04005, places=6)
        schema_max = coinpaprika_market_cli.build_input(max_results=1000)
        self.assertAlmostEqual(coinpaprika_market_cli.estimate_cap(schema_max), 2.00005, places=6)
        self.assertAlmostEqual(
            coinpaprika_market_cli.estimate_cap(payload, memory_mb=2048),
            0.0061,
            places=6,
        )
        url = coinpaprika_market_cli.build_run_url(max_charge_usd=0.00605, memory_mb=512)
        self.assertIn(
            "/acts/benthepythondev~coinpaprika-market-scraper/run-sync-get-dataset-items?",
            url,
        )
        self.assertIn("maxTotalChargeUsd=0.00605", url)
        self.assertIn("memory=512", url)

    def test_coinpaprika_url_and_age(self) -> None:
        self.assertEqual(
            coinpaprika_market_cli.coinpaprika_url("btc-bitcoin"),
            "https://coinpaprika.com/coin/btc-bitcoin/",
        )
        self.assertEqual(
            coinpaprika_market_cli.coinpaprika_url("abc/def"),
            "https://coinpaprika.com/coin/abc%2Fdef/",
        )
        self.assertIsNone(coinpaprika_market_cli.coinpaprika_url(""))
        self.assertIsNone(coinpaprika_market_cli.coinpaprika_url(None))
        self.assertEqual(
            coinpaprika_market_cli.data_age_minutes(
                "2026-12-17T00:28:05Z",
                "2026-12-17T00:28:39.920607+00:00",
            ),
            0,
        )
        self.assertEqual(
            coinpaprika_market_cli.data_age_minutes(
                "2026-12-17T00:00:00Z",
                "2026-12-17T00:05:30Z",
            ),
            5,
        )
        self.assertEqual(
            coinpaprika_market_cli.data_age_minutes(
                "2026-12-17T01:00:00Z",
                "2026-12-17T00:00:00Z",
            ),
            0,
        )
        self.assertIsNone(coinpaprika_market_cli.data_age_minutes("", "2026-12-17T00:00:00Z"))
        self.assertIsNone(
            coinpaprika_market_cli.data_age_minutes("not-a-date", "2026-12-17T00:00:00Z")
        )

    def test_derived_ratios_handle_missing_and_zero_values(self) -> None:
        self.assertAlmostEqual(
            coinpaprika_market_cli.volume_to_market_cap({"volume_24h": 100, "market_cap_usd": 1000}),
            0.1,
            places=6,
        )
        self.assertIsNone(
            coinpaprika_market_cli.volume_to_market_cap({"volume_24h": 100, "market_cap_usd": 0})
        )
        self.assertIsNone(
            coinpaprika_market_cli.volume_to_market_cap({"volume_24h": "bad", "market_cap_usd": 10})
        )
        self.assertIsNone(coinpaprika_market_cli.volume_to_market_cap({}))
        self.assertAlmostEqual(
            coinpaprika_market_cli.circulating_supply_pct(
                {"circulating_supply": 19700000, "max_supply": 21000000}
            ),
            93.8095,
            places=4,
        )
        self.assertEqual(
            coinpaprika_market_cli.circulating_supply_pct(
                {"circulating_supply": "100", "max_supply": "1000"}
            ),
            10.0,
        )
        self.assertIsNone(
            coinpaprika_market_cli.circulating_supply_pct(
                {"circulating_supply": 100, "max_supply": 0}
            )
        )
        self.assertIsNone(
            coinpaprika_market_cli.circulating_supply_pct(
                {"circulating_supply": None, "max_supply": 21000000}
            )
        )

    def test_normalize_rows_adds_derived_fields_and_run_stats(self) -> None:
        rows = coinpaprika_market_cli.normalize_rows(RAW_ROWS)
        self.assertEqual(len(rows), 3)
        first = rows[0]
        self.assertEqual(first["coinpaprika_url"], "https://coinpaprika.com/coin/btc-bitcoin/")
        self.assertEqual(first["data_age_minutes"], 0)
        self.assertAlmostEqual(first["volume_market_cap_ratio"], 0.020536, places=6)
        self.assertIsNone(first["circulating_supply_pct"])
        self.assertEqual(first["records_returned"], 3)
        self.assertEqual(first["total_market_cap_usd"], 891505013628)
        self.assertAlmostEqual(first["total_volume_24h_usd"], 18413251983.43, places=2)
        self.assertEqual(first["top_rank"], 1)
        self.assertEqual(first["gainers_returned"], 0)
        self.assertEqual(first["losers_returned"], 3)
        self.assertEqual(first["name"], "Bitcoin")
        self.assertEqual(first["source"], "CoinPaprika")
        self.assertEqual(
            rows[1]["coinpaprika_url"],
            "https://coinpaprika.com/coin/wbtc-wrapped-bitcoin/",
        )
        self.assertAlmostEqual(rows[1]["volume_market_cap_ratio"], 0.039738, places=6)
        self.assertIsNone(rows[1]["circulating_supply_pct"])
        self.assertEqual(
            rows[2]["coinpaprika_url"],
            "https://coinpaprika.com/coin/bch-bitcoin-cash/",
        )
        self.assertIsNone(rows[2]["circulating_supply_pct"])

    def test_normalize_rows_filters_no_results_sentinel(self) -> None:
        sentinel = {
            "status": "no_results",
            "message": "The run finished and found no results for this input.",
        }
        self.assertEqual(coinpaprika_market_cli.normalize_rows([sentinel]), [])
        self.assertIsNone(coinpaprika_market_cli.normalize_row(sentinel))
        self.assertEqual(
            coinpaprika_market_cli.normalize_rows([sentinel, RAW_ROWS[0]]),
            coinpaprika_market_cli.normalize_rows([RAW_ROWS[0]]),
        )
        self.assertEqual(coinpaprika_market_cli.summarize([]), "0 coin records returned")

    def test_derived_fields_handle_missing_and_invalid_values(self) -> None:
        row = coinpaprika_market_cli.normalize_row(INCOMPLETE_ROW)
        self.assertIsNone(row["coinpaprika_url"])
        self.assertIsNone(row["data_age_minutes"])
        self.assertIsNone(row["volume_market_cap_ratio"])
        self.assertIsNone(row["circulating_supply_pct"])
        self.assertEqual(row["records_returned"], 1)
        self.assertEqual(row["total_market_cap_usd"], 0)
        self.assertEqual(row["total_volume_24h_usd"], 0)
        self.assertIsNone(row["top_rank"])
        self.assertEqual(row["gainers_returned"], 0)
        self.assertEqual(row["losers_returned"], 0)

        missing = coinpaprika_market_cli.normalize_row(
            {"coin_id": "x", "source": "CoinPaprika", "scraped_at": "2026-12-17T00:00:00Z"}
        )
        self.assertEqual(missing["coinpaprika_url"], "https://coinpaprika.com/coin/x/")
        self.assertIsNone(missing["data_age_minutes"])
        self.assertIsNone(missing["volume_market_cap_ratio"])
        self.assertIsNone(missing["circulating_supply_pct"])

    def test_summarize_counts_gainers_and_losers(self) -> None:
        rows = coinpaprika_market_cli.normalize_rows(RAW_ROWS)
        self.assertEqual(
            coinpaprika_market_cli.summarize(rows),
            "3 coin record(s), 0 up, 3 down, top rank #1",
        )
        mixed = coinpaprika_market_cli.normalize_rows(
            [
                {**RAW_ROWS[0], "percent_change_24h": 2.5},
                {**RAW_ROWS[1], "percent_change_24h": 0},
            ]
        )
        self.assertEqual(
            coinpaprika_market_cli.summarize(mixed),
            "2 coin record(s), 1 up, 0 down, top rank #1",
        )

    def test_csv_output_keeps_all_columns(self) -> None:
        rows = coinpaprika_market_cli.normalize_rows([RAW_ROWS[0], INCOMPLETE_ROW])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "coins.csv"
            coinpaprika_market_cli.write_csv(rows, str(path))
            with path.open(encoding="utf-8") as handle:
                out = list(csv.DictReader(handle))
        self.assertEqual(len(out), 2)
        self.assertEqual(list(out[0].keys()), coinpaprika_market_cli.CSV_COLUMNS)
        self.assertEqual(len(coinpaprika_market_cli.CSV_COLUMNS), 24)
        self.assertEqual(out[0]["coin_id"], "btc-bitcoin")
        self.assertEqual(out[0]["coinpaprika_url"], "https://coinpaprika.com/coin/btc-bitcoin/")
        self.assertEqual(out[0]["data_age_minutes"], "0")
        self.assertEqual(out[0]["records_returned"], "2")
        self.assertEqual(out[1]["coin_id"], "")
        self.assertEqual(out[1]["coinpaprika_url"], "")
        self.assertEqual(out[1]["data_age_minutes"], "")
        self.assertEqual(out[1]["circulating_supply_pct"], "")

    def test_python_cli_dry_run(self) -> None:
        result = subprocess.run(
            [sys.executable, "python/coinpaprika_market_cli.py", "--dry-run"],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        payload = json.loads(result.stdout)
        self.assertEqual(payload["input"], {"maxResults": 3, "query": "bitcoin"})
        self.assertAlmostEqual(payload["max_total_charge_usd"], 0.00605, places=6)
        self.assertAlmostEqual(payload["estimated_max_charge_usd"], 0.00605, places=6)
        self.assertIn("memory=512", payload["url"])
        self.assertIn("maxTotalChargeUsd=0.00605", payload["url"])

        custom = subprocess.run(
            [
                sys.executable,
                "python/coinpaprika_market_cli.py",
                "--query",
                "bitcoin",
                "--max-results",
                "20",
                "--max-charge",
                "0.06",
                "--dry-run",
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        out = json.loads(custom.stdout)
        self.assertEqual(out["input"], {"maxResults": 20, "query": "bitcoin"})
        self.assertAlmostEqual(out["max_total_charge_usd"], 0.06, places=6)
        self.assertAlmostEqual(out["estimated_max_charge_usd"], 0.04005, places=6)

        empty_query = subprocess.run(
            [
                sys.executable,
                "python/coinpaprika_market_cli.py",
                "--query",
                "",
                "--dry-run",
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        self.assertEqual(json.loads(empty_query.stdout)["input"], {"maxResults": 3})

    def test_cli_invalid_input_exits_nonzero(self) -> None:
        py = subprocess.run(
            [sys.executable, "python/coinpaprika_market_cli.py", "--memory", "64", "--dry-run"],
            cwd=ROOT,
            text=True,
            capture_output=True,
        )
        self.assertEqual(py.returncode, 2)
        self.assertIn("Input error", py.stderr)
        node = subprocess.run(
            ["node", "node/coinpaprika_market_cli.mjs", "--max-charge", "0", "--dry-run"],
            cwd=ROOT,
            text=True,
            capture_output=True,
        )
        self.assertEqual(node.returncode, 2)
        self.assertIn("Input error", node.stderr)
        node_unknown = subprocess.run(
            ["node", "node/coinpaprika_market_cli.mjs", "--unknown", "--dry-run"],
            cwd=ROOT,
            text=True,
            capture_output=True,
        )
        self.assertEqual(node_unknown.returncode, 2)
        self.assertIn("Input error", node_unknown.stderr)

    def test_node_cli_dry_run(self) -> None:
        result = subprocess.run(
            ["node", "node/coinpaprika_market_cli.mjs", "--dry-run"],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        payload = json.loads(result.stdout)
        self.assertEqual(payload["input"], {"maxResults": 3, "query": "bitcoin"})
        self.assertAlmostEqual(payload["max_total_charge_usd"], 0.00605, places=6)
        self.assertIn("memory=512", payload["url"])

    def test_python_and_node_dry_run_agree(self) -> None:
        args = [
            "--query",
            "bitcoin",
            "--max-results",
            "20",
            "--max-charge",
            "0.06",
            "--timeout",
            "120",
            "--dry-run",
        ]
        py = subprocess.run(
            [sys.executable, "python/coinpaprika_market_cli.py", *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        node = subprocess.run(
            ["node", "node/coinpaprika_market_cli.mjs", *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        self.assertEqual(json.loads(py.stdout), json.loads(node.stdout))

    def test_sample_output_and_snapshot_contract(self) -> None:
        sample = json.loads((ROOT / "examples/sample-output.json").read_text(encoding="utf-8"))
        self.assertEqual(sample, coinpaprika_market_cli.normalize_rows(RAW_ROWS))
        sample_input = json.loads((ROOT / "examples/sample-input.json").read_text(encoding="utf-8"))
        self.assertEqual(sample_input, {"query": "bitcoin", "maxResults": 3})
        snapshot = json.loads((ROOT / "schema/actor-snapshot.json").read_text(encoding="utf-8"))
        self.assertEqual(snapshot["actor"]["id"], "ktTTOfmkb6Sw1bcaS")
        self.assertEqual(snapshot["actor"]["fullName"], "benthepythondev/coinpaprika-market-scraper")
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-default-dataset-item"]["FREE"],
            0.002,
            places=6,
        )
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-default-dataset-item"]["GOLD"],
            0.0016,
            places=6,
        )
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-actor-start"]["FREE"],
            0.00005,
            places=6,
        )
        self.assertEqual(snapshot["sampleRun"]["runId"], "S93KtZxGDIPmlbbdp")
        self.assertEqual(snapshot["sampleRun"]["datasetId"], "h9U8FAZpCqs6NSErN")
        self.assertEqual(snapshot["sampleRun"]["rows"], 3)
        self.assertEqual(snapshot["noMatchRun"]["runId"], "6z7IyqbKBLb2fAg9h")
        self.assertEqual(snapshot["noMatchRun"]["sentinelRow"]["status"], "no_results")
        self.assertEqual(snapshot["defaultRunOptions"]["memoryMbytes"], 512)
        self.assertEqual(snapshot["verifiedAt"], "2026-12-17")

    def test_schema_copies_are_valid(self) -> None:
        input_schema = json.loads((ROOT / "schema/input-schema.json").read_text(encoding="utf-8"))
        self.assertEqual(input_schema["properties"]["maxResults"]["default"], 3)
        self.assertEqual(input_schema["properties"]["maxResults"]["prefill"], 3)
        self.assertEqual(input_schema["properties"]["maxResults"]["minimum"], 1)
        self.assertEqual(input_schema["properties"]["maxResults"]["maximum"], 1000)
        self.assertEqual(input_schema["properties"]["query"]["default"], "bitcoin")
        self.assertEqual(input_schema["properties"]["query"]["prefill"], "bitcoin")
        dataset_schema = json.loads((ROOT / "schema/dataset-schema.json").read_text(encoding="utf-8"))
        fields = dataset_schema["views"]["overview"]["transformation"]["fields"]
        self.assertEqual(
            fields,
            [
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
            ],
        )
        output_schema = json.loads((ROOT / "schema/output-schema.json").read_text(encoding="utf-8"))
        self.assertIn("results", output_schema["properties"])

    def test_readme_and_skill_contract(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in (
            "https://apify.com/benthepythondev/coinpaprika-market-scraper",
            "python/coinpaprika_market_cli.py",
            "node/coinpaprika_market_cli.mjs",
            "maxTotalChargeUsd",
            "maxResults",
            "coinpaprika.com",
            "coinpaprika_url",
            "data_age_minutes",
            "no_results",
            "query",
            "0.00605",
        ):
            self.assertIn(needle, readme)
        skill = (ROOT / "skills/coinpaprika-market-scraper-starter/SKILL.md").read_text(
            encoding="utf-8"
        )
        self.assertTrue(skill.startswith("---\nname: coinpaprika-market-scraper-starter\n"))
        llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
        self.assertIn("CoinPaprika Market Scraper", llms)
        self.assertIn("maxResults", llms)
        self.assertIn("coinpaprika.com", llms)
        self.assertIn("coinpaprika_url", llms)
        self.assertIn("no_results", llms)


if __name__ == "__main__":
    unittest.main()
