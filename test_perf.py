import json, sqlite3, unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import events, monitor, usage


class Performance(unittest.TestCase):
    def test_old_views_and_window_expiry(self):
        db = monitor.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("insert into views(t,ms) values(1,350)")
        monitor.record(db, 1, dict(used=3, elapsed=10, initial=1, rss=90))
        w = monitor.Window(db, 10)
        self.assertEqual(w.read(10)["p95"], 350)
        w.sample(20, dict(used=0.1, elapsed=10, initial=0, rss=25))
        w.view(20, 3.2)
        self.assertEqual(w.read(20)["rss"], 90)
        self.assertEqual(
            w.read(86401),
            dict(
                samples=1,
                cpu=1.0,
                steady_cpu=1.0,
                steady_seconds=10,
                seconds=10,
                rss=25,
                views=1,
                p95=4,
            ),
        )
        self.assertIsNone(w.read(86421)["p95"])

    def test_hourly_late_and_cutoff(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        usage.init(db)

        def add(t):
            db.execute(
                "insert into events(id,t,vendor,tokens,cache,a) values(?,?,'demo',1,0,2)",
                (str(t), t),
            )

        def total():
            return sum(x[5] for x in usage.hourly(db, "demo", 250))

        add(249)
        add(251)
        add(3700)
        self.assertEqual(total(), 2)
        add(3800)
        self.assertEqual(total(), 3)
        db.execute("update events set tokens=4 where t=3700")
        self.assertEqual(total(), 6)
        db.execute("delete from events where t=3800")
        self.assertEqual(total(), 5)

    def test_usage_windows_are_exact_and_match_events(self):
        now = 10 * usage.WEEK + 1234
        with TemporaryDirectory() as d:
            root = Path(d)
            for name in (".codex/sessions", ".claude/projects", ".gemini/antigravity-cli/brain"):
                (root / name).mkdir(parents=True)
            db = sqlite3.connect(root / "monitor.db")
            self.addCleanup(db.close)
            usage.init(db)
            spans = {1: 3600, 6: 21600, 24: 86400, 168: usage.WEEK}
            ages = [-1, 0, 1800] + [s + x for s in spans.values() for x in (-1, 0, 1)]
            for i, age in enumerate(ages):
                for j, vendor in enumerate(("codex", "claude")):
                    a = None if i % 3 == 0 else 2**i / 8
                    db.execute(
                        "insert into events(id,t,vendor,sid,project,role,issue,tokens,cache,a) values(?,?,?,?,?,?,?,?,?,?)",
                        (f"{i}-{j}", now - age, vendor, "s", f"p{i % 2}", f"r{j}", "-", 2**i, i, a),
                    )
            # The previous week sets the multiplier behind e.
            db.execute(
                "insert into events(id,t,vendor,sid,project,role,issue,tokens,cache,a) values('old',?,'codex','s','p','r','-',1,0,120)",
                (now - 10 * 86400,),
            )
            db.commit()
            with (
                patch.object(usage, "DB", root / "monitor.db"),
                patch.object(usage, "HOME", root),
                patch.object(usage, "ORCA", root),
                patch.object(usage.time, "time", return_value=now),
                patch.object(usage, "cached_label", return_value=None),
                patch.object(usage, "prices", return_value=[]),
                patch.object(usage, "resolve", return_value=(None, 52, False)),
                patch.object(usage.attribution, "members", return_value={}),
            ):
                c = usage.collect()
            c = json.loads(json.dumps(c))  # as the page receives it
            self.assertNotEqual(c["windows"]["codex"]["L"], c["windows"]["claude"]["L"])
            for hours, span in spans.items():
                rows = c["rows"] if hours == 168 else c["short"][str(hours)]
                # Inclusive start and end; one second outside either edge is left out.
                inside = [i for i, age in enumerate(ages) if 0 <= age <= span]
                self.assertEqual(sum(r["tokens"] for r in rows), 2 * sum(2**i for i in inside))
                for key, column in (("role", "role"), ("project", "project")):
                    pie = {}
                    for r in rows:
                        pie[r[key]] = pie.get(r[key], 0) + r["tokens"]
                    direct = dict(db.execute(
                        f"select {column},sum(tokens) from events where t between ? and ? group by 1", (now - span, now)))
                    self.assertEqual(pie, direct)
                priced = db.execute("select sum(a) from events where t between ? and ?", (now - span, now)).fetchone()[0]
                self.assertAlmostEqual(sum(r["a"] or 0 for r in rows), priced or 0)
                converted = sum(
                    a / c["windows"][vendor]["L"]
                    for vendor, a in db.execute(
                        "select vendor,sum(a) from events where t between ? and ? group by 1", (now - span, now))
                    if a is not None
                )
                self.assertAlmostEqual(sum(r["e"] or 0 for r in rows), converted)
                if hours != 168:  # unpriced usage stays visible as null beside priced usage
                    self.assertTrue(any(r["a"] is None and r["e"] is None and r["tokens"] for r in rows))

    def test_changes_only(self):
        with TemporaryDirectory() as d:
            f = Path(d) / "events"
            f.write_text('{"id":1}\n')
            self.assertEqual(events.cached(f, json.loads), {"id": 1})
            with patch.object(Path, "read_bytes", side_effect=AssertionError):
                self.assertEqual(events.cached(f, json.loads), {"id": 1})
            f.write_text('{"id":123}\n')
            self.assertEqual(events.cached(f, json.loads), {"id": 123})

    def test_compressed_snapshot_refreshes_fast_fields(self):
        import gzip

        state = {"c": {"rows": ["abc" * 4000]}, "sensor": {"gpu": 2}}
        for value in (2, 3):
            state["sensor"] = {"gpu": value}
            raw, encoding = monitor.data_body(state, "gzip")
            self.assertEqual(encoding, "gzip")
            self.assertEqual(json.loads(gzip.decompress(raw)), state)
        state["c"] = None
        raw, encoding = monitor.data_body(state, "identity")
        self.assertEqual(json.loads(raw), state)
        self.assertIsNone(encoding)

    def test_job_accounting(self):
        import jobcpu
        import sys

        jobcpu.measure(
            "demo", jobcpu.check_output, [sys.executable, "-c", "sum(range(100000))"]
        )
        t, job, own, child = jobcpu.pending.pop()
        self.assertEqual(job, "demo")
        self.assertGreater(child, 0)
        self.assertGreaterEqual(own, 0)

    def test_migration_preserves_old_views(self):
        with TemporaryDirectory() as d:
            path = Path(d) / "stats"
            db = sqlite3.connect(path)
            db.execute("create table views(t integer,ms real)")
            db.execute("insert into views values(10,5)")
            db.commit()
            db.close()
            db = monitor.connect(path)
            self.assertEqual(
                db.execute("select address,route from views").fetchone(), (None, None)
            )
            db.close()

    def test_histogram_matches_exact_rank_and_evicts_peaks(self):
        db = monitor.connect(":memory:")
        self.addCleanup(db.close)
        w = monitor.Window(db, 0)
        for t in range(1, 101):
            w.sample(t, dict(used=0.1, elapsed=1, rss=101 - t, initial=0))
            w.view(t, t - 0.01)
        self.assertEqual(w.read(100)["p95"], 95)
        self.assertEqual(w.read(86450)["rss"], 50)
        self.assertEqual(w.read(86450)["p95"], 98)

    def test_relay_cache_removes_text(self):
        raw = (
            json.dumps(
                dict(id="x", local=True, lines=["Orca｜依頼｜private", "private"])
            ).encode()
            + b"\n"
        )
        self.assertNotIn("private", str(list(events.envelopes(raw))))
