import unittest
from delivery import classify


class Deadlines(unittest.TestCase):
    def test_boundaries(self):
        items = [
            dict(created_at="2026-01-01T00:00:00Z", due=d)
            for d in (
                "2026-01-01T23:59:59Z",
                "2026-01-02T00:00:00Z",
                "2026-01-03T00:00:00Z",
                "2026-01-03T00:00:01Z",
                None,
            )
        ]
        self.assertEqual(
            classify(items, 1767312000),
            dict(total=5, overdue=1, soon=2, later=1, undated=1, oldest_seconds=86400),
        )
