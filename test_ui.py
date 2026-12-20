import re
import unittest
from pathlib import Path

PAGE = (Path(__file__).resolve().parent / "index.html").read_text()


class DashboardPage(unittest.TestCase):
    def test_page_is_self_contained(self):
        self.assertNotRegex(
            PAGE, r"<(script|link|img|iframe)[^>]+(src|href)=[\"']?(https?:)?//"
        )
        self.assertNotIn("@import", PAGE)
        hosts = set(re.findall(r"https?://([\w.-]+)", PAGE))
        self.assertLessEqual(hosts, {"www.w3.org", "github.com"})

    def test_values_are_not_parsed_as_markup(self):
        for sink in (
            "innerHTML",
            "outerHTML",
            "insertAdjacentHTML",
            "document.write",
            "eval(",
            "new Function",
        ):
            self.assertNotIn(sink, PAGE)

    def test_reads_only_the_monitor_endpoints(self):
        self.assertEqual(
            set(re.findall(r"get\(`?\"?(/[a-z]+)", PAGE)),
            {"/live", "/data", "/history"},
        )
        self.assertIn('u.port = "47800"; u.pathname = "/todos"', PAGE)

    def test_no_private_paths_or_addresses(self):
        self.assertNotRegex(PAGE, r"/(?:Users|Volumes|home)/|\b\d{1,3}(\.\d{1,3}){3}\b")


if __name__ == "__main__":
    unittest.main()
