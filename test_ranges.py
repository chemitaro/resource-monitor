import sqlite3
import unittest

from events import relay_stats
from monitor import aggregate, connect, record, history
from usage import window


class RangeTests(unittest.TestCase):
    def test_time_weighted_slopes(self):
        rates = window([(0, 1, 604800), (8000, 2, 604800), (10000, 4, 604800)], 10800)[
            "rates"
        ]
        self.assertEqual([x["hours"] for x in rates], [1, 3, 6, 12, 24])
        self.assertEqual(rates[0]["speed"], 5.04)
        self.assertEqual(rates[1]["speed"], 1.68)
        self.assertFalse(rates[1]["provisional"])
        self.assertTrue(rates[2]["provisional"])
        self.assertEqual(window([(10000, 0, 604800)], 10800)["rates"], [])

    def test_core_averages_ignore_unobserved_samples(self):
        rows = [
            {"seconds": 5},
            {"cores": [50, 100], "seconds": 2},
            {"cores": [80, 40], "seconds": 1},
        ]
        self.assertEqual(aggregate(rows)["cores"], [60, 80])

    def test_partial_bucket_visible(self):
        db = connect(":memory:")
        self.addCleanup(db.close)
        for t in [290, 300, 310]:
            record(db, t, dict(cpu=12, cores=[25, 45], seconds=10))
        rows = history(db, 6, 311)
        self.assertEqual([r["t"] for r in rows], [0, 300, 310])
        self.assertEqual(rows[-1]["cores"], [25, 45])

    def test_first_seen_and_cancel(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        rows = []

        def add(key, name):
            rows.append(
                dict(
                    id=str(len(rows)),
                    original=key,
                    local=name.startswith("Orca"),
                    lines=[name],
                )
            )

        add("a", "Orca｜依頼｜")
        self.assertEqual(relay_stats(rows, {}, db, 100)["traffic"]["events"], [])
        add("a", "Orca｜取消｜")
        add("b", "Orca｜依頼｜")
        add("b", "Dot｜進み具合｜")
        add("b", "Dot｜質問｜")
        add("b", "Orca｜回答｜")
        add("b", "Orca｜補足｜")
        add("b", "Dot｜最終｜")
        relay_stats(rows, {}, db, 160)
        result = relay_stats(rows, {}, db, 220)
        self.assertEqual(result["open"], 0)
        self.assertEqual(result["traffic"]["events"], [[160, 3, 3]])
        add("c", "Orca｜依頼｜")
        self.assertEqual(
            relay_stats(rows, {}, db, 900)["traffic"]["coverage"],
            [[100, 220], [900, 900]],
        )
