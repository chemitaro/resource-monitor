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
