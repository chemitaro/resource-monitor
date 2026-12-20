import re
import unittest
from pathlib import Path


class PublicDocumentation(unittest.TestCase):
    def test_local_links_resolve_inside_repository(self):
        root = Path(__file__).resolve().parent
        for filename in ("README.md", "AGENTS.md", "docs/design.md"):
            page = root / filename
            for link in re.findall(r"\]\(([^)#]+)", page.read_text()):
                if "://" not in link:
                    target = (page.parent / link).resolve()
                    self.assertTrue(target.is_relative_to(root) and target.is_file(), link)
