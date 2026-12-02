"""Tests for the developer-handover-from-proposal skill's build script. Standard library only."""
import os
import re
import shutil
import sys
import tempfile
import unittest
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "developer-handover-from-proposal")
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(SKILL, "scripts"))

import build_handover  # noqa: E402

SAMPLE = """---
client: Acme
phase: "Phase 1"
project: "Demo Build"
month: "January 2027"
---

::: {custom-style="Callout"}
**PURPOSE.** By the final demo the system runs end to end.
:::

# 1. Context and goal

Acme needs a demo.

| Item | Decision |
|---------|--------------------|
| Scope | Two accounts only. |
| Changes | Change control. |
"""


class FrontMatter(unittest.TestCase):
    def test_reads_keys_and_body(self):
        meta, body = build_handover.read_front_matter(SAMPLE)
        self.assertEqual(meta["client"], "Acme")
        self.assertEqual(meta["phase"], "Phase 1")
        self.assertIn("# 1. Context and goal", body)

    def test_missing_key_exits(self):
        with self.assertRaises(SystemExit):
            build_handover.read_front_matter("---\nclient: Acme\n---\nbody\n")

    def test_skeleton_has_every_required_key(self):
        with open(os.path.join(SKILL, "references", "skeleton.md"), encoding="utf-8") as fh:
            block = re.search(r"```markdown\n(.*?)\n```", fh.read(), re.S).group(1)
        meta, _ = build_handover.read_front_matter(block)
        for key in build_handover.REQUIRED:
            self.assertIn(key, meta)


@unittest.skipUnless(shutil.which("pandoc"), "pandoc is not installed")
class Build(unittest.TestCase):
    def test_builds_a_styled_docx(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, out = os.path.join(tmp, "h.md"), os.path.join(tmp, "h.docx")
            with open(src, "w", encoding="utf-8") as fh:
                fh.write(SAMPLE)
            self.assertEqual(build_handover.main([src, out]), 0)
            with zipfile.ZipFile(out) as z:
                names = z.namelist()
                doc = z.read("word/document.xml").decode("utf-8")
                styles = z.read("word/styles.xml").decode("utf-8")
                footer = z.read("word/footer1.xml").decode("utf-8")
            self.assertIn("word/header1.xml", names)
            self.assertIn("Acme Phase 1: Demo Build", footer)
            self.assertIn("<w:tbl>", doc)
            self.assertIn('w:val="Callout"', doc)
            self.assertIn("ACME", doc)
            self.assertEqual(len(re.findall(r'w:styleId="Callout"', styles)), 1)


if __name__ == "__main__":
    unittest.main()
