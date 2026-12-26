import unittest
from usage import window
from events import queue_stats, relay_stats, run_stats


class Events(unittest.TestCase):
    def test_claude_holds_and_uses_day(self):
        points = [[0, 60, 604800], [10000, 61, 604800], [24000, 63, 604800]]
        w = window(points, 36000, "claude")
        self.assertEqual((w["remaining"], w["speed"], w["asof"]), (37, 0.76, 24000))
        self.assertEqual(window(points, 36000)["remaining"], 37)
        self.assertIsNone(window(points, 604800, "claude")["remaining"])
        self.assertIsNone(
            window(points + [[25000, 59, 604800]], 36000, "claude")["speed"]
        )

    def test_sparse_readings_use_a_day_for_every_vendor(self):
        points = [[0, 10, 604800], [80000, 19, 604800], [87860, 20, 604800]]
        for vendor in ("codex", "claude", "antigravity"):
            w = window(points, 100000, vendor)
            self.assertEqual((w["remaining"], w["speed"]), (80, 0.81))
            self.assertTrue(w["carry"])
            self.assertFalse(w["provisional"])

    def test_reset_without_new_reset_timestamp(self):
        points = [[0, 65, 604800], [30000, 0, 604800], [32100, 1, 604800]]
        w = window(points, 33599, "claude")
        self.assertIsNone(w["speed"])
        self.assertEqual(w["speed_reason"], "reset")
        self.assertIsNone(window(points, 33600, "claude")["speed"])
        points.append([33600, 1, 604800])
        w = window(points, 33600, "claude")
        self.assertEqual(w["speed"], 1.68)
        self.assertTrue(w["provisional"])
        self.assertFalse(window(points + [[51600, 1, 604800]], 51600, "claude")["provisional"])
        self.assertEqual(window([], 36000)["speed_reason"], "waiting")

    def test_open_intervals_have_no_release_but_accrue_time_to_now(self):
        rows = [(1, "acquired", "a"), (86403, "acquired", "b"),
                (86404, "acquired", "c"), (86405, "browser_done", "b")]
        g = queue_stats(rows, 86410, 3)
        self.assertEqual(g["intervals"], [[10, None], [86403, None], [86404, None]])
        self.assertEqual((g["busy"], g["peak"], g["limit_seconds"]), (3, 3, 6))
        g = queue_stats(rows + [(86410, "released", "c")], 86410, 3)
        self.assertEqual(g["busy"], 2)
        self.assertIn([86404, 86410], g["intervals"])

    def test_short_overlap(self):
        rows = [
            (1, "browser_wait", "a"),
            (2, "acquired", "a"),
            (5, "acquired", "b"),
            (9, "released", "b"),
            (9, "acquired", "c"),
            (12, "released", "c"),
            (27, "browser_done", "a"),
            (28, "released", "a"),
        ]
        g = queue_stats(rows, 30, 2)
        self.assertEqual(
            (g["peak"], g["limit_seconds"], g["wait"], g["work"], g["release"]),
            (2, 7, 1, 25, 1),
        )
        self.assertIn([2, 28], g["intervals"])
        self.assertEqual(
            queue_stats([(0, "acquired", "a"), (10, "released", "a")], 86405, 1)[
                "limit_seconds"
            ],
            5,
        )

    def test_requests(self):
        a = dict(
            local=True,
            lines=["Orca｜依頼｜"],
            original="r",
            reply_to="orca_session_id:one",
        )
        b = dict(local=False, lines=["```", "Dot｜最終｜"], original="r")
        c = dict(b, lines=["```", "Dot｜質問｜"])
        r = relay_stats([a, a, c, b, b, c], {"one": "repo"})
        self.assertEqual((r["requests"], r["completed"], r["open"]), (1, 1, 0))
        self.assertEqual(r["products"][0]["project"], "repo")
        self.assertFalse(r["week"])

    def test_no_double_send(self):
        import tempfile, json
        from pathlib import Path

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            f = root / "requests" / "x"
            (f / "runs" / "a").mkdir(parents=True)
            t = "1970-01-01T00:00:20Z"
            r = dict(
                mode="run",
                run="a",
                started_at=t,
                error_code="HUMAN_VERIFICATION_REQUIRED",
            )
            (f / "meta.json").write_text(
                json.dumps(
                    dict(
                        submission=dict(armed_at=t),
                        runs=[r, dict(r, mode="recover"), dict(r, mode="dry_run")],
                    )
                )
            )
            (f / "runs" / "a" / "result.json").write_text('{"sent":"unknown"}')
            v = run_stats(root, 40)
            self.assertEqual(
                (v["requests"], v["human"], v["attempts"], v["unknown"]), (1, 1, 1, 1)
            )

    def test_limit_change_and_open(self):
        g = queue_stats(
            [(2, "acquired", "a"), (3, "acquired", "b")], 10, 2, [(0, 3), (7, 2)]
        )
        self.assertEqual((g["busy"], g["limit_seconds"]), (2, 3))

    def test_summary_events(self):
        import monitor, summary, json

        b = dict(
            busy=1,
            capacity=3,
            running=1,
            completed=2,
            gemini=dict(
                peak=3, limit_seconds=26.5, attempts=5, sent=4, intervals=[[0, 1]]
            ),
            relay=dict(requests=3, completed=2, week=False, products=[]),
        )
        raw = summary.encode(dict(b=b), {}, 50, monitor.connect(":memory:"))
        data = json.loads(raw)
        self.assertEqual(data["gemini_24h"], dict(peak=3, limit_seconds=26.5))
        self.assertEqual(data["gemini_7d"]["sent"], 4)
        self.assertEqual(data["dot_log"]["requests"], 3)
        self.assertFalse(data["dot_log"]["week"])
        self.assertNotIn(b"intervals", raw)
        self.assertLessEqual(len(raw), 2048)
