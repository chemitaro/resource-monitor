import unittest
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import monitor, usage


class Measurement(unittest.TestCase):
    def test_bot_and_skill(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "synthetic.jsonl"
            skill = dict(
                type="assistant",
                cwd="/example/.orca/bots/demo",
                message=dict(
                    content=[
                        dict(type="tool_use", name="Skill", input=dict(skill="specify"))
                    ],
                    model="test",
                    id="s",
                    usage=dict(input_tokens=10, output_tokens=4),
                ),
                timestamp="2026-01-01T00:00:00Z",
            )
            path.write_text(json.dumps(skill) + "\n")
            db = monitor.connect(":memory:")
            usage.init(db)
            usage.ingest(db, path, "claude", members={"demo": "sample"})
            self.assertEqual(
                db.execute("select project,role,tokens from events").fetchone(),
                ("sample", "specify", 14),
            )

    def test_cpu_total_keeps_initial_cost(self):
        db = monitor.connect(":memory:")
        for t, used in [(10, 5), (20, 0.05), (30, 0.05)]:
            monitor.record(
                db, t, dict(elapsed=10, used=used, rss=20, initial=int(t == 10))
            )
        result = monitor.trial(db, 40)
        self.assertAlmostEqual(result["cpu"], 17)
        self.assertAlmostEqual(result["steady_cpu"], 0.5)

    def test_new_temperature_does_not_relabel_old_peak(self):
        row = monitor.aggregate([{"temp": 109}, {"temp": 95, "cpu_temp": 80}])
        self.assertEqual((row["temp_max"], row["cpu_temp"]), (109, 80))

    def test_header_migration_preserves_totals_and_earlier_role(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "sample.jsonl"
            db = monitor.connect(":memory:")
            usage.init(db)
            with path.open("w") as out:
                for i in range(2):
                    block = dict(
                        type="tool_use", name="Skill", input=dict(skill="implement")
                    )
                    msg = dict(
                        content=[block] if i else [],
                        id=str(i),
                        model="m",
                        usage=dict(input_tokens=10, output_tokens=1),
                    )
                    print(
                        json.dumps(
                            dict(
                                type="assistant",
                                message=msg,
                                cwd="/example/.orca/bots/demo",
                                timestamp=f"2026-01-01T00:00:0{i}Z",
                            )
                        ),
                        file=out,
                    )
            usage.ingest(db, path, "claude")
            db.execute("update events set role='unknown',project='unknown'")
            db.execute(
                "update cursor set ctx=json_remove(ctx,'$.role','$.fallback','$.classified')"
            )
            for _ in range(2):
                usage.ingest(db, path, "claude", members={"demo": "repo"})
                self.assertEqual(
                    db.execute(
                        "select role,project,tokens from events order by t"
                    ).fetchall(),
                    [("bot", "repo", 11), ("implement", "repo", 11)],
                )
