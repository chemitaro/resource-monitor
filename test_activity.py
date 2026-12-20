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

    def test_exact_activity_labels(self):
        from activity import activity_statuses

        def row(key, status, listed=True):
            return dict(
                orcaSessionId=key,
                state="working",
                activity=dict(listed=listed, status=status),
                prompt="private",
                children=[dict(state="working")],
            )

        a = row("a", "monitoring")
        page = dict(
            worktrees=[
                dict(
                    agents=[
                        a,
                        a,
                        row("b", "waiting"),
                        row("c", "done"),
                        row("d", "failed"),
                        row("e", "future"),
                        row("f", None),
                        row("g", "done", False),
                    ]
                )
            ],
            truncated=False,
            hostScope=dict(omittedHostIds=[]),
        )
        stats, lookup = activity_statuses(page)
        self.assertEqual(
            stats["counts"],
            {"monitoring": 1, "waiting": 1, "done": 1, "failed": 1, "future": 1},
        )
        self.assertEqual(stats["missing"], 1)
        self.assertNotIn("private", str(stats))
        self.assertEqual(lookup["a"]["status"], "monitoring")
        self.assertFalse(lookup["g"]["listed"])
        page["truncated"] = True
        self.assertTrue(activity_statuses(page)[0]["partial"])
        page["truncated"] = False
        page["hostScope"]["omittedHostIds"] = ["other"]
        self.assertTrue(activity_statuses(page)[0]["partial"])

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
