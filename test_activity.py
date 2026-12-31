from tempfile import TemporaryDirectory
from pathlib import Path
import unittest
from events import relay_stats


class Activity(unittest.TestCase):
    def test_progress_is_not_completion(self):
        rows = [
            dict(original="r", local=True, lines=["Orca｜依頼｜"]),
            dict(original="r", local=False, lines=["```", "Dot｜進み具合｜"]),
        ]
        self.assertEqual(relay_stats(rows, {})["open"], 1)
        rows.append(dict(original="r", local=False, lines=["```", "Dot｜最終｜"]))
        self.assertEqual(relay_stats(rows, {})["completed"], 1)

    def test_groups_and_session_cost_keys(self):
        import activity, sqlite3, json
        from unittest.mock import patch

        def row(i, status, group="working"):
            return dict(
                id=f"chat:agent-session:{i}",
                name="title",
                group=group,
                status=status,
                project="alpha",
                model="test",
                vendor="codex",
                since=None,
                working=0,
                total=0,
                more=0,
                team=[],
            )

        root = row(1, "done")
        root.update(
            memberIds=["chat:agent-session:2", "chat:agent-session:3"],
            working=1,
            total=2,
            more=1,
            team=[dict(row(2, "monitoring"), depth=1, dim=False, urgent=True)],
        )
        page = dict(
            schema="orca-web.monitor/v1",
            at="2026-01-01T00:00:00Z",
            stale=False,
            items=[
                root,
                row(3, "waiting", "needs_action"),
                row(4, "blocked", "needs_action"),
                row(5, "unknown", "unknown"),
            ],
        )
        with (
            TemporaryDirectory() as folder,
            patch.object(activity, "ORCA", Path(folder)),
            patch.object(activity, "DB", Path(folder) / "usage.db"),
        ):
            db = sqlite3.connect(Path(folder) / "agent-session-domain.db")
            db.execute(
                "create table agent_session_records(session_id text primary key,record_json text)"
            )
            db.execute(
                "insert into agent_session_records values(?,?)",
                (
                    "1",
                    json.dumps(
                        dict(
                            providerHandleChain=[
                                dict(handle={k: v})
                                for k, v in [
                                    ("nativeId", "x"),
                                    ("sessionId", "x"),
                                    ("threadId", "y"),
                                ]
                            ]
                        )
                    ),
                ),
            )
            for i in ("2", "3"):
                db.execute(
                    "insert into agent_session_records values(?,?)",
                    (
                        i,
                        json.dumps(
                            dict(providerHandleChain=[dict(handle=dict(sessionId=i))])
                        ),
                    ),
                )
            db.commit()
            db.close()
            import usage

            db = sqlite3.connect(activity.DB)
            usage.init(db)
            for sid, t, tokens, contract in [
                ("x", 100, 10, "first"),
                ("y", 4000, 20, "second"),
                ("2", 4100, 40, "first"),
                ("3", 4001, 80, "first"),
            ]:
                db.execute(
                    "insert into events values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        sid,
                        t,
                        contract,
                        sid,
                        "alpha",
                        "implement",
                        "iss-1",
                        "m",
                        tokens,
                        2,
                        4,
                        tokens - 5,
                        1,
                        1,
                        1,
                    ),
                )
            db.commit()
            db.close()
            stats = activity.agent_card(
                page, {"first": {"L": 2}, "second": {"L": 4}}, 5000
            )
            windows = {"first": {"L": 2}}
            with patch.object(
                activity.sqlite3, "connect", wraps=sqlite3.connect
            ) as connect:
                activity.agent_card(page, windows, 7599)
                reads = connect.call_count
                self.assertGreater(reads, 0)
                self.assertEqual(
                    activity.agent_card(page, windows, 7600)["rows"][0]["hour"][
                        "tokens"
                    ],
                    20,
                )
                self.assertEqual(connect.call_count, reads)
                self.assertEqual(
                    activity.agent_card(page, windows, 7601)["rows"][0]["hour"][
                        "tokens"
                    ],
                    0,
                )
                self.assertGreater(connect.call_count, reads)
            self.assertEqual(stats["at"], 1767225600)
            self.assertEqual(stats["running"], 3)
            rows = stats["rows"]
            self.assertEqual(
                [r["status"] for r in rows],
                ["done", "monitoring", "waiting", "blocked", "unknown"],
            )
            self.assertEqual(
                rows[0]["cost"], dict(tokens=30, e=3, normal=20, cache=8, output=2)
            )
            self.assertEqual(rows[0]["hour"]["tokens"], 20)
            self.assertEqual(rows[0]["groupCost"]["tokens"], 150)
            self.assertEqual(rows[0]["groupHour"]["tokens"], 140)
            self.assertIsNone(rows[-1]["cost"])
            self.assertEqual(rows[1]["cost"]["tokens"], 40)
            self.assertIsNone(
                activity.agent_card(page, {}, 5000)["rows"][0]["cost"]["e"]
            )
            self.assertFalse(rows[0]["dim"])
            self.assertEqual(rows[1]["depth"], 1)
            self.assertEqual(rows[1]["more"], 1)
            # An orca-web without the mark reads as not urgent.
            self.assertEqual([r["urgent"] for r in rows[:3]], [False, True, False])
            self.assertNotIn("chat:agent-session:", str(stats))
            # The conversation title passes through; an orca-web without it still works.
            self.assertIsNone(rows[0]["subtitle"])
            root["subtitle"] = "Home"
            self.assertEqual(activity.agent_card(page)["rows"][0]["subtitle"], "Home")
            page["items"] = []
            self.assertEqual(activity.agent_card(page)["running"], 0)
            page["stale"] = True
            self.assertIsNone(activity.agent_card(page)["running"])

    def test_unavailable_is_not_zero(self):
        import activity
        from unittest.mock import patch

        with patch.object(activity, "HTTPConnection", side_effect=OSError):
            self.assertIsNone(activity.read_activity()["running"])

    def test_background_collection_never_reads_card(self):
        import activity
        from unittest.mock import patch

        with (
            TemporaryDirectory() as folder,
            patch.object(activity, "HOME", Path(folder)),
            patch.object(activity, "agents", return_value=([], 0)),
            patch.object(activity, "relay_projects", return_value={}),
            patch.object(activity.subprocess, "check_output", return_value=b""),
            patch.object(activity, "read_activity") as read,
        ):
            activity.collect()
            read.assert_not_called()
