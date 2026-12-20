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
