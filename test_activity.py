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

    def page(self, *trees):
        return dict(
            schema="orca-web.worktree-summary/v1",
            stale=False,
            connection=dict(state="connected"),
            worktrees=list(trees),
        )

    def test_web_marks_are_not_activity_states(self):
        from activity import activity_statuses

        marks = [
            "working",
            "working",
            "waiting",
            "blocked",
            "done",
            "sleeping",
            "unknown",
        ]
        rows = [
            dict(
                id=f"chat:agent-session:{i}",
                mark=mark,
                agentType="claude",
                workingMode="monitoring" if i in (0, 3) else None,
                activity=dict(status="failed"),
                detail="private",
            )
            for i, mark in enumerate(marks)
        ]
        page = self.page(dict(id="w", project=dict(name="alpha"), agents=rows))
        command = dict(
            schema="orca-web.apexes/v1",
            stale=False,
            connection={"state": "connected"},
            items=[],
            unlinked=rows,
        )
        stats, lookup = activity_statuses(page, command)
        self.assertEqual(stats["running"], 2)
        self.assertEqual(
            stats["counts"],
            dict(
                working=1,
                monitoring=1,
                waiting=1,
                blocked=1,
                unknown=1,
            ),
        )
        self.assertEqual(lookup["0"]["status"], "monitoring")
        self.assertEqual(stats["rows"][3]["status"], "blocked")
        self.assertEqual(stats["rows"][0]["project"], "alpha")
        self.assertNotIn("private", str(stats))
        self.assertNotIn("chat:agent-session:", str(stats))
        page["stale"] = True
        with self.assertRaises(ValueError):
            activity_statuses(page, command)

    def test_order_across_worktrees(self):
        from activity import activity_statuses

        def row(i, mark="working"):
            return dict(
                id=str(i), mark=mark, agentType=str(i), since="2026-01-01T00:00:00Z"
            )

        def member(i, parent=None):
            return dict(
                kind="agent",
                key=str(i),
                agentId=str(i),
                parentKey=parent,
                model={"model": "test"},
                title="worker",
            )

        page = self.page(
            dict(
                id="a",
                agents=[row(1, "done"), row(2, "sleeping"), row(4), row(7, "unknown")],
            ),
            dict(
                id="b",
                agents=[row(3), row(5, "done"), row(6, "unknown"), row(8, "waiting")],
            ),
        )
        command = dict(
            schema="orca-web.apexes/v1",
            stale=False,
            connection={"state": "connected"},
            items=[
                dict(
                    id="1",
                    group="working",
                    team=[
                        member(2),
                        member(4, "2"),
                        member(3),
                        member(5),
                        dict(kind="dispatch", status="live", key="job"),
                        member(8, "missing"),
                    ],
                ),
                dict(id="6", group="sleeping", team=[]),
            ],
            unlinked=[dict(id="7")],
        )
        stats, _ = activity_statuses(page, command)
        self.assertEqual(
            [(r["vendor"], r["depth"], r["dim"]) for r in stats["rows"]],
            [
                ("1", 0, False),
                ("2", 1, True),
                ("4", 2, False),
                ("3", 1, False),
                ("8", 0, False),
                ("7", 0, False),
            ],
        )
        self.assertEqual(stats["running"], 3)
        self.assertEqual(stats["rows"][0]["mark"], "done")
        command["stale"] = True
        with self.assertRaises(ValueError):
            activity_statuses(page, command)
        self.assertEqual(stats["rows"][2]["model"], "test")
        self.assertTrue(stats["partial"])
        self.assertEqual(stats["rows"][2]["since"], 1767225600)

    def test_missing_command_keeps_other_streams(self):
        import activity
        from unittest.mock import patch

        with (
            patch.object(activity, "read_activity", side_effect=FileNotFoundError),
            patch.object(activity, "agents", return_value=[]),
            patch.object(activity, "relay_projects", return_value={}),
            TemporaryDirectory() as folder,
            patch.object(activity, "HOME", Path(folder)),
            patch.object(activity.subprocess, "check_output", return_value=b""),
        ):
            result = activity.collect()
            self.assertIsNone(result["orca"])
            self.assertEqual(result["agents"], [])

    def test_when_closed_never_runs_cli(self):
        import activity
        from unittest.mock import patch

        with (
            TemporaryDirectory() as folder,
            patch.object(activity, "HOME", Path(folder)),
            patch.object(activity, "agents", return_value=[]),
            patch.object(activity, "relay_projects", return_value={}),
            patch.object(activity.subprocess, "check_output", return_value=b""),
            patch.object(activity, "read_activity") as read,
        ):
            self.assertIsNone(activity.collect(visible=False)["orca"])
            read.assert_not_called()
