import unittest
from plans import resolve


class Plans(unittest.TestCase):
    def test_ambiguous(self):
        self.assertEqual(
            resolve("codex", "pro", {"monthly": 42}, [12, 42]), ("pro", 42, False)
        )
        self.assertEqual(
            resolve("claude", "max", {"monthly": 42}, [12]), ("max", 42, True)
        )

    def test_unique(self):
        self.assertEqual(
            resolve("codex", "plus", {"monthly": 42}, [12]), ("plus", 12, True)
        )
        self.assertEqual(
            resolve("antigravity", None, {"monthly": 42}, []), (None, 42, False)
        )

    def test_summary_reports_plan_and_mismatch(self):
        import json, monitor, summary

        w = {"plan": "tier", "mismatch": True, "points": [[123, 45]]}
        data = summary.encode(
            {"c": {"windows": {"vendor": w}}}, {}, 10, monitor.connect(":memory:")
        )
        self.assertEqual(
            json.loads(data)["provider_windows"]["vendor"],
            {"plan": "tier", "mismatch": True},
        )

    def test_contract_vendors_outlive_usage_rows(self):
        import json, os, tempfile, monitor, summary, usage
        from pathlib import Path
        from unittest.mock import patch

        # One detail at 2024-01-01 00:00:00 UTC. Its seven-day cutoff is inclusive.
        end = 1704067200 + 604800
        vendors = {"gemini": "codex", "claude": "claude", "east": "antigravity", "west": "antigravity"}
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, MONITOR_PROJECT=""):
            home = Path(tmp)
            fees = home / ".config/resource-monitor/subscriptions.json"
            fees.parent.mkdir(parents=True)
            for key in vendors:
                (home / key).mkdir()
            fees.write_text(json.dumps({
                key: dict(provider=v, root=str(home / key), account="fixture-" + key)
                for key, v in vendors.items()
            }))
            (home / "orca-usage-readings.json").write_text(json.dumps({"series": {
                "local|antigravity|fixture-east|gemini-weekly": {"points": [[end, 40, end + 86400]]}
            }}))
            item = home / "east/sample/.system_generated/logs/transcript_full.jsonl"
            item.parent.mkdir(parents=True)
            item.write_text(json.dumps(dict(type="PLANNER_RESPONSE", step_index=1,
                timestamp="2024-01-01T00:00:00Z", input_tokens=1, output_tokens=1)) + "\n")
            os.utime(item, (end, end))
            db = monitor.connect(":memory:")
            self.addCleanup(db.close)
            for t, expected in ((end, ["east"]), (end + 1, [])):
                with self.subTest(t=t), patch.multiple(usage, HOME=home, ORCA=home, DB=":memory:",
                        cached_label=lambda *_: None), patch.object(usage.time, "time", return_value=t):
                    c = usage.collect()
                    self.assertEqual(c["errors"], [])
                    self.assertEqual([r["contract"] for r in c["rows"]], expected)
                    self.assertEqual(c["windows"]["east"]["remaining"], 60)
                    self.assertEqual(c.get("contract_vendors"), vendors)
                    self.assertEqual(set(c["windows"]), set(vendors))
                    payload = json.dumps(c)
                    self.assertNotIn("fixture-", payload)
                    self.assertNotIn(str(home), payload)
                    raw = summary.encode({"c": c}, {}, t, db)
                    self.assertIsNotNone(raw)
                    legacy = {k: v for k, v in c.items() if k != "contract_vendors"}
                    self.assertEqual(raw, summary.encode({"c": legacy}, {}, t, db))
                    for w in json.loads(raw)["provider_windows"].values():
                        self.assertNotIn("vendor", w)

    def test_reuse_plan_until_expiration(self):
        from plans import cached_label

        calls = []

        def read(*args):
            calls.append(args)
            return "pro"

        self.assertEqual(cached_label("codex", "sample", 0, read), "pro")
        cached_label("codex", "sample", 300, read)
        self.assertEqual(len(calls), 1)
        cached_label("codex", "sample", 3601, read)
        self.assertEqual(len(calls), 2)
