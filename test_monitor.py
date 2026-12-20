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
