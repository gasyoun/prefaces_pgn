"""Check the committed and regenerated PGN contents on local files only."""

import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest


PREFACES = Path(__file__).resolve().parents[1] / "prefaces"
LOCALES = {"en": ("Page", ".md"), "ru": ("Страница", ".ru.md")}
SECTIONS = (
    "title", "dedication", "foreword-1", "foreword-2", "foreword-3",
    "contents-1", "contents-2", "preface-1", "preface-2", "preface-3",
)


class CombinedNavigationTest(unittest.TestCase):
    def check_contents(self, path, label):
        markdown = path.read_text(encoding="utf-8")
        links = re.findall(
            rf"(?m)^- \[({label} \d\d .+?)\]\(#([^)]+)\)$", markdown
        )
        headings = re.findall(rf"(?m)^## ({label} \d\d .+)$", markdown)
        self.assertEqual([text for text, _ in links], headings)
        self.assertEqual(
            [fragment for _, fragment in links],
            [f"{label.lower()}-{i:02}--{section}-vol-1"
             for i, section in enumerate(SECTIONS, 1)],
        )
        return markdown

    def test_committed_contents(self):
        for locale, (label, _) in LOCALES.items():
            with self.subTest(locale=locale):
                self.check_contents(PREFACES / f"pgnpref_all.{locale}.md", label)

    def test_builder_preserves_contents_and_page_metadata(self):
        with tempfile.TemporaryDirectory(prefix="pgn-preface-") as tmp:
            folder = Path(tmp)
            script = folder / "build_combined.py"
            shutil.copyfile(PREFACES / script.name, script)
            for page in PREFACES.glob("pgnpref[0-9][0-9]*.md"):
                shutil.copyfile(page, folder / page.name)
            subprocess.run(
                [sys.executable, str(script)], check=True, capture_output=True,
                env={**os.environ, "DICT": "pgn"}, timeout=15,
            )
            for locale, (label, suffix) in LOCALES.items():
                with self.subTest(locale=locale):
                    markdown = self.check_contents(folder / f"pgnpref_all.{locale}.md", label)
                    self.assertNotRegex(markdown, r"(?m)^source_scan:")
                    for i in range(1, 11):
                        source = (folder / f"pgnpref{i:02}{suffix}").read_text(encoding="utf-8")
                        metadata = dict(re.findall(
                            r"(?m)^(source_page|source_scan|volume|source_url):[ \t]*([^\n]+)$",
                            source,
                        ))
                        header = (
                            f"## {label} {i:02} — {metadata['source_page']}"
                            f" (vol. {metadata['volume']})"
                        )
                        section = markdown.split(f"\n{header}\n", 1)[1].split("\n## ", 1)[0]
                        self.assertIn(f"[{metadata['source_scan']}]({metadata['source_url']})", section)


if __name__ == "__main__":
    unittest.main()
