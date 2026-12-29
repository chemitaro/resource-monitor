import hashlib
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

import design

CSS = """/* :root { --ds-bg: comment; } */
:root { --ds-bg: old; --ds-gap: 4px; --ds-unused: 1px; }
@media print { :root { --ds-bg: print; } }
:root {
  --ds-bg: white;
}
:root[data-theme="dark"] { --ds-bg: black; }
"""
PAGE = """<style>
/* document-design begin */
/* document-design end */
:root { --ds-gap: 2px; }
body { background: var(--ds-bg); gap: var(--ds-gap); }
</style>
"""


class SharedDesign(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = Path(folder.name) / "source"
        self.page = Path(folder.name) / "index.html"
        self.page.write_text(PAGE)
        css = self.repo / "assets/design-system/ds.css"
        css.parent.mkdir(parents=True)
        css.write_text(CSS)
        (self.repo / "package.json").write_text('{"name": "document-design", "version": "1.2.0"}')
        self.git("init", "-q")
        self.git("remote", "add", "origin", design.SOURCE + ".git")
        self.git("add", ".")
        self.git("commit", "-qm", "example")
        self.git("tag", "-a", "v1.2.0", "-m", "example")
        self.git("tag", "v1.3.0")
        self.pin = ("v1.2.0", self.git("rev-parse", "HEAD"), hashlib.sha256(CSS.encode()).hexdigest())

    def git(self, *args):
        identity = ("-c", "user.name=example", "-c", "user.email=example@example.invalid")
        unsigned = ("-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", "-c", "core.hooksPath=/dev/null")
        return subprocess.check_output(["git", "-C", self.repo, *identity, *unsigned, *args], text=True).strip()

    def test_writes_only_the_used_effective_values_and_is_repeatable(self):
        design.update(self.page, self.repo, *self.pin)
        text = self.page.read_text()
        rules = re.findall(r"([^{}\n]+) \{\n  --ds-bg: (\w+);\n(  --ds-gap: 4px;\n)?\}", text)
        self.assertEqual(
            rules,
            [
                (":root", "white", "  --ds-gap: 4px;\n"),
                (':root:not([data-theme="light"])', "black", ""),
                (':root[data-theme="dark"]', "black", ""),
            ],
        )
        self.assertNotIn("--ds-unused", text)
        for value in self.pin:
            self.assertIn(value, text)
        self.assertTrue(text.endswith(PAGE.split("document-design end */\n")[1]))
        design.update(self.page, self.repo, *self.pin)
        self.assertEqual(self.page.read_text(), text)

    def refuse(self, message, pin=None, page=PAGE):
        self.page.write_text(page)
        with self.assertRaisesRegex(ValueError, message):
            design.update(self.page, self.repo, *(pin or self.pin))
        self.assertEqual(self.page.read_text(), page)

    def test_a_different_release_is_never_written(self):
        tag, commit, digest = self.pin
        self.refuse("commit", (tag, "0" * 40, digest))
        self.refuse("sha256", (tag, commit, "0" * 64))
        self.refuse("version", ("v1.3.0", commit, digest))
        self.git("remote", "set-url", "origin", "https://example.invalid/other.git")
        self.refuse("origin")

    def test_a_missing_repeated_or_reversed_block_is_never_written(self):
        begin, end = "/* document-design begin */\n", "/* document-design end */\n"
        for page in (
            PAGE.replace(begin, ""),
            PAGE.replace(end, ""),
            PAGE.replace(begin + end, (begin + end) * 2),
            PAGE.replace(begin + end, end + begin),
        ):
            with self.subTest(page=page):
                self.refuse("block", page=page)

    def test_a_token_missing_from_the_release_is_never_written(self):
        self.refuse("--ds-new", page=PAGE.replace("var(--ds-gap)", "var(--ds-new)"))

    def test_check_reports_a_difference_without_writing(self):
        self.assertFalse(design.update(self.page, self.repo, *self.pin, check=True))
        self.assertEqual(self.page.read_text(), PAGE)
        design.update(self.page, self.repo, *self.pin)
        self.assertTrue(design.update(self.page, self.repo, *self.pin, check=True))


class PublishedPage(unittest.TestCase):
    def test_shared_values_are_the_generated_ones(self):
        page = design.PAGE.read_text()
        before, block, after = design.split(page)
        digest, body = re.search(r"block sha256 ([0-9a-f]{64})\n.*?\*/\n(.*)/\* document-design end", block, re.S).groups()
        self.assertEqual(hashlib.sha256(body.encode()).hexdigest(), digest, "edited by hand")
        self.assertEqual(set(re.findall(r"(--ds-[\w-]+)\s*:", before + after)), {"--ds-gutter"})
        used = set(re.findall(r"var\((--ds-[\w-]+)", page))
        self.assertLessEqual(used, set(re.findall(r"(--ds-[\w-]+):", body)))


if __name__ == "__main__":
    unittest.main()
