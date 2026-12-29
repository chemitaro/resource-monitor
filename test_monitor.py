import unittest
import monitor as m


class Test(unittest.TestCase):
    def test_history(self):
        db = m.connect(":memory:")
        for t in (0, 10, 100):
            m.record(db, t, dict(cpu=t, gpu=None))
        rows = m.history(db, 1, 100)
        self.assertEqual(rows[0]["gpu"], None)
        self.assertEqual(rows[-1]["cpu"], 100)
        self.assertTrue(any(r.get("gap") for r in rows))

    def test_size(self):
        import json, summary

        rows = [
            dict(
                project="機" * 80 + str(i),
                role="unknown",
                issue="-",
                tokens=10,
                t=1,
                e=None,
            )
            for i in range(30)
        ]
        raw = summary.encode(dict(c=dict(rows=rows)), {}, 1, m.connect(":memory:"))
        self.assertLessEqual(len(raw), 2048)
        d = json.loads(raw)
        self.assertEqual(d["unknown_share"], 1)
        self.assertEqual(len(d["top_consumers"]) + d["omitted"]["consumers"], 30)
        self.assertIsNone(d["overlap_pressure_seconds"])

    def test_summary_limits_after_omitting_details(self):
        import json, summary

        db = m.connect(":memory:")
        self.addCleanup(db.close)
        window = dict(remaining=0, reset=None, source="週")
        state = dict(c=dict(windows={"vendor": window}))
        base = summary.encode(state, {}, 1, db)
        self.assertIn("週".encode(), base)

        # Zero tokens keep unknown_share null. The omitted counts stay one digit,
        # so the detail-free byte length is unchanged by adding these records.
        state["c"]["rows"] = [
            dict(project="例", role="dev", issue="-", tokens=0, t=1, e=None)
        ]
        state["d"] = dict(prs=[dict(repo="例", number=1, merged=1)])
        for size in (2048, 2049, 4096, 4097):
            with self.subTest(size=size):
                window["source"] = "週" + "x" * (size - len(base))
                raw = summary.encode(state, {}, 1, db)
                if size == 4097:
                    self.assertIsNone(raw)
                    continue
                self.assertIsNotNone(raw)
                self.assertEqual(len(raw), size)
                data = json.loads(raw)
                self.assertEqual(data["version"], 1)
                self.assertEqual(data["provider_windows"]["vendor"], window)
                self.assertEqual(data["top_consumers"], [])
                self.assertEqual(data["recent_merged_prs"], [])
                self.assertEqual(data["omitted"], {"consumers": 1, "prs": 1})

    def test_window(self):
        from usage import window

        w = window(
            [[1, 100, 2], [10, 0, 604810], [3610, 99, 604810], [3620, 100, 604810]],
            3620,
        )
        self.assertEqual(w["points"][0], [10, 100])
        self.assertEqual(w["points"][-2:], [[3610, 1], [3620, 0]])
        self.assertIsNone(window([[1, 100, 2]], 3)["remaining"])

    def test_cost(self):
        from usage import price, leverage

        self.assertEqual(price("gpt-6.3-astra", 1000000, 0, 0, 0, 0), 16)
        self.assertEqual(leverage(2400, 260), 40)
        self.assertIsNone(leverage(None, 260))

    def test_claude_56_cost_per_million_tokens(self):
        from usage import price

        for model, expected in (
            ("claude-opus-5-6", (4, 0.2, 5, 8, 20)),
            ("claude-sonnet-5-6", (2, 0.1, 2.5, 4, 10)),
        ):
            for index, rate in enumerate(expected):
                with self.subTest(model=model, index=index):
                    counts = [0] * 5
                    counts[index] = 1_000_000
                    self.assertEqual(price(model, *counts), rate)

    def test_replay_partial_and_private(self):
        import tempfile, usage, json
        from pathlib import Path

        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "call.jsonl"
            event = dict(
                timestamp="2026-12-20T00:00:00Z",
                type="assistant",
                message=dict(
                    id="x",
                    model="claude-opus-5-5",
                    content="private prompt",
                    usage=dict(
                        input_tokens=2, cache_read_input_tokens=10, output_tokens=4
                    ),
                ),
            )
            db = m.connect(":memory:")
            usage.init(db)
            f.write_text(json.dumps(event))
            usage.ingest(db, f, "claude")
            self.assertEqual(db.execute("select count(*) from events").fetchone()[0], 0)
            with f.open("a") as out:
                out.write("\n" + json.dumps(event) + "\n")
            usage.ingest(db, f, "claude")
            self.assertEqual(
                db.execute("select sum(tokens) from events").fetchone()[0], 16
            )
            self.assertNotIn("private prompt", "".join(db.iterdump()))

    def test_contract_sum(self):
        from usage import leverage

        fees = [leverage(2400, 260), leverage(600, 260)]
        self.assertEqual(sum(20 / L for L in fees), 2.5)

    def test_no_speed_for_reset_or_saturation(self):
        from usage import window

        self.assertIsNone(
            window([[10, 100, 604810], [1010, 100, 604810]], 1010)["speed"]
        )
        self.assertIsNone(window([[10, 40, 604810], [1010, 1, 605810]], 1010)["speed"])

    def test_large_view_transfer(self):
        import gzip

        raw = b'{"key": "value"}' * 300
        self.assertEqual(m.transfer(raw, "identity"), (raw, None))
        body, encoding = m.transfer(raw, "gzip, deflate, br")
        self.assertEqual(encoding, "gzip")
        self.assertEqual(gzip.decompress(body), raw)
        self.assertLess(len(body), len(raw))
