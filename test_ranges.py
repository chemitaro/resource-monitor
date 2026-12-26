import sqlite3
import unittest

from events import relay_stats
from monitor import aggregate, connect, record, history
from usage import window


class RangeTests(unittest.TestCase):
    def test_short_weekly_rates(self):
        for used, expected in ((11, 3.36), (10, 0)):
            with self.subTest(used=used):
                rates = window([(0, 10, 604800), (600, used, 604800),
                                (1800, used, 604800)], 1800)["rates"]
                self.assertEqual([(r["hours"], r["seconds"], r["speed"], r["provisional"])
                                  for r in rates if r["hours"] in (6, 12)],
                                 [(6, 1800, expected, True), (12, 1800, expected, True)])

    def test_rate_boundaries(self):
        for middle in [(600, 12, None), (600, None, 604800), (0, 12, 604800),
                       (600, 9, 604800), (600, 0, 604800)]:
            with self.subTest(middle=middle):
                points = [(0, 10, 604800), middle, (600, 12, 604800)]
                self.assertEqual(window(points, 900)["rates"], [])
        for points in [[], [(0, 10, 604800)], [(0, 100, 604800), (60, 100, 604800)],
                       [(0, 10, 604800), (901, 15, 604800)],
                       [(0, 10, 604800), (600, 1, 605400)]]:
            self.assertEqual(window(points, 900)["rates"], [])

    def test_resume_after_correction_uses_only_new_interval(self):
        points = [(0, 10, 604800), (300, 8, 604800), (900, 9, 604800)]
        rates = window(points, 900)["rates"]
        self.assertEqual([(r["speed"], r["seconds"]) for r in rates if r["hours"] == 6],
                         [(10.08, 600)])

    def test_split_and_complete_windows(self):
        for hours in (8, 12):
            points = [(0, 10, 604800), (7200, 14, 604800), (hours * 3600, 16, 604800)]
            rates = {r["hours"]: r for r in window(points, hours * 3600)["rates"]}
            self.assertEqual(rates[6]["speed"], 0.56)
            self.assertEqual(rates[12]["speed"], 1.26 if hours == 8 else 0.84)
            self.assertEqual(rates[12]["provisional"], hours == 8)

    def test_unobserved_tail_never_counts_as_idle(self):
        points = [(10000, 10, 600000), (11800, 11, 600000)]
        for vendor in ("openai", "claude", "antigravity"):
            rates = window(points, 70000, vendor)["rates"]
            self.assertEqual([r["hours"] for r in rates], [24])
            for r in window(points, 13600, vendor)["rates"]:
                self.assertEqual((r["seconds"], r["speed"]), (1800, 3.36))
            self.assertIsNone(window(points[:1], 20000, vendor)["speed"])
            self.assertEqual(window(points[::-1], 13600, vendor)["rates"], [])

    def test_first_weekly_reading_requires_confirmed_boundary(self):
        for used in (0, 1):
            current = (11800, used, 614800)
            points = [(9900, 90, 10000), current]
            w = window(points, 13600, "claude", window_minutes=10080)
            self.assertEqual(w["points"], [[11800, 100 - used]])
            self.assertEqual([(r["seconds"], r["speed"]) for r in w["rates"]
                              if r["hours"] == 6], [(1800, 3.36 * used)])
            for history, minutes in [([current], 10080), (points, None), (points, 60),
                                     ([(9900, 90, 10001), current], 10080),
                                     ([(9900, 90, 10000), (10000, used, 614800)], 10080)]:
                self.assertEqual(window(history, 13600, "claude", window_minutes=minutes)["rates"], [])

    def test_expired_week_cannot_restart_from_reposted_reset_jitter(self):
        first = (9700, 97, 10000)
        replay = [(10000, 97, 10060), (10030, 98, 10060)]
        for history in (
            [first, replay[0]],
            [first, *replay],
            [first, (9950, None, 10000), *replay],
            [first, (10000, 97, 9880), *replay],
            [first, (10000, 97, 10000), *replay],
            [first, (10000, 0, 614800), *replay],
            [first, (10000, 97, 10120), (10030, 98, 10120)],
        ):
            with self.subTest(history=history):
                w = window(history, 10030, window_minutes=10080)
                self.assertEqual(w["rates"], [])
                self.assertIsNone(w["remaining"])
                self.assertIsNone(w["asof"])
                self.assertIsNone(w["reset"])

    def test_repost_requires_a_known_matching_week_end(self):
        first = (9700, 97, 10000)
        for delta in (-120, 120):
            self.assertEqual(window([first, (9800, 98, 10000 + delta)], 9800)["reset"], 10000)
        readings = [(10000, 97, 10120), (10030, 98, 10120)]
        for history in (readings, [(9700, None, 10000), *readings]):
            self.assertEqual(window(history, 10030)["rates"][0]["speed"], 201.6)
        split = window([first, (10000, 1, 10121)], 10000, window_minutes=10080)
        self.assertEqual((split["reset"], split["rates"]), (10121, []))
        # An exact weekly transition still confirms the start. A gap cannot prove it.
        boundary = window([first, (10000, 0, 614800)], 10000, window_minutes=10080)
        self.assertEqual((boundary["remaining"], boundary["rates"]), (100, []))
        current = (10300, 1, 614800)
        for history, expected in (([first, current], [20.16]), ([first, *readings, current], [])):
            w = window(history, 10300, window_minutes=10080)
            self.assertEqual((w["reset"], w["remaining"]), (614800, 99))
            self.assertEqual([r["speed"] for r in w["rates"] if r["hours"] == 6], expected)

    def test_before_gap_reset_cannot_confirm_a_new_week(self):
        history = [(9200, 50, 10000), (9500, None, 10000), (9700, 80, 10060)]
        self.assertEqual(window(history, 9700)["reset"], 10060)
        new_week = window(history + [(10300, 1, 614800)], 10300, window_minutes=10080)
        self.assertEqual(new_week["rates"], [])
        replay = window(history + [(10000, 80, 10120), (10030, 81, 10120)], 10030)
        self.assertIsNone(replay["remaining"])

    def test_week_start_cannot_locate_consumption_inside_a_shorter_window(self):
        w = window([(9900, 90, 10000), (38800, 4, 614800)], 38800,
                   "claude", window_minutes=10080)
        self.assertEqual([(r["hours"], r["speed"]) for r in w["rates"]],
                         [(12, 0.84), (24, 0.84)])

    def test_windows_anchor_to_last_observation_and_expire_independently(self):
        points = [(100000 + i * 3600, 10 + i, 600000) for i in range(14)]
        end = points[-1][0]
        for age, expected in [(0, [6, 12]), (1, [6, 12]), (300, [6, 12]),
                              (21599, [6, 12]), (21600, [12]), (43200, [])]:
            with self.subTest(age=age):
                w = window(points, end + age)
                self.assertEqual(w["asof"], end)
                self.assertEqual([(r["hours"], r["speed"], r["seconds"], r["provisional"])
                                  for r in w["rates"] if r["hours"] in (6, 12)],
                                 [(h, 1.68, h * 3600, False) for h in expected])
        self.assertIsNone(window(points, end + 86400)["speed"])

    def test_time_weighted_slopes(self):
        rates = window([(0, 1, 604800), (8000, 2, 604800), (10000, 4, 604800)], 10800)[
            "rates"
        ]
        self.assertEqual([x["hours"] for x in rates], [1, 3, 6, 12, 24])
        self.assertEqual(rates[0]["speed"], 5.04)
        self.assertEqual(rates[1]["speed"], 1.814)
        self.assertTrue(rates[1]["provisional"])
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
