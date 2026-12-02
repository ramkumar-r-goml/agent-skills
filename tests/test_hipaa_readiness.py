"""Tests for the hipaa-code-readiness skill's signal scanner. Standard library only."""
import contextlib
import io
import json
import os
import re
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "hipaa-code-readiness")
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(SKILL, "scripts"))

import scan_signals  # noqa: E402

SECRET = "sk_live_9f8e7d6c5b4a3210"
FILES = {
    "app/main.py": (
        "from fastapi import FastAPI\nimport boto3\n"
        "app = FastAPI()\n"
        "s3 = boto3.client('s3')\n"
        "@app.get('/patients/{pid}')\n"
        "def get(pid):\n"
        "    logger.info(f'loaded patient {pid} ssn')\n"
        "    return requests.get('http://records.internal-vendor.com/x', verify=False)\n"
        "API_KEY = '%s'\n" % SECRET +
        "DEBUG = True\n"
    ),
    "app/safe.py": (
        "logger.info('request done')\n"
        "token = os.environ['TOKEN']\n"
        "x = requests.get('http://localhost:8000')\n"
        "logger.info(patient_record)  # hipaa-ignore\n"
    ),
    "infra/main.tf": 'resource "aws_s3_bucket" "b" {\n  acl = "public-read"\n}\n',
    "llm/ask.py": "prompt = f'Summarize diagnosis for {patient_name}'\nimport openai\n",
    "tests/test_x.py": "logger.info('patient 123')\n",
    "node_modules/pkg/index.js": "console.log('patient ssn')\n",
}


def build(tmp):
    for rel, text in FILES.items():
        path = os.path.join(tmp, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)


class Scanner(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        build(cls.tmp.name)
        cls.result = scan_signals.scan(cls.tmp.name)
        cls.rules = {(s["rule"], s["file"]) for s in cls.result["signals"]}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_finds_the_expected_signals(self):
        for rule, f in [("LOG-PHI", "app/main.py"), ("TLS-PLAIN-HTTP", "app/main.py"), ("TLS-VERIFY-OFF", "app/main.py"),
                        ("SECRET-LITERAL", "app/main.py"), ("DEBUG-ON", "app/main.py"),
                        ("IAC-NOT-ENCRYPTED", "infra/main.tf"), ("LLM-PHI-IN-PROMPT", "llm/ask.py"),
                        ("LLM-THIRD-PARTY", "llm/ask.py")]:
            self.assertIn((rule, f), self.rules)

    def test_safe_lines_are_quiet(self):
        self.assertNotIn(("TLS-PLAIN-HTTP", "app/safe.py"), self.rules)
        self.assertNotIn(("SECRET-LITERAL", "app/safe.py"), self.rules)
        self.assertNotIn(("LOG-PHI", "app/safe.py"), self.rules)  # hipaa-ignore

    def test_skips_vendored_folders(self):
        self.assertFalse([s for s in self.result["signals"] if s["file"].startswith("node_modules")])

    def test_marks_test_files(self):
        hits = [s for s in self.result["signals"] if s["file"].startswith("tests/")]
        self.assertTrue(hits and all(s["in_tests"] for s in hits))

    def test_inventory(self):
        self.assertIn("s3", self.result["aws_services"])
        self.assertEqual(self.result["route_files"][0]["file"], "app/main.py")

    def test_never_prints_secret_values_or_lines(self):
        for out in (json.dumps(self.result), scan_signals.render(self.result)):
            self.assertNotIn(SECRET, out)
            self.assertNotIn("records.internal-vendor.com", out)

    def test_cli(self):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(scan_signals.main([self.tmp.name, "--json"]), 0)
            self.assertEqual(scan_signals.main(["/no/such/dir"]), 2)


class SkillFiles(unittest.TestCase):
    def test_paths_in_skill_md_exist(self):
        with open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8") as fh:
            body = fh.read()
        paths = set(re.findall(r"`((?:references|scripts)/[\w./-]+)`", body))
        self.assertTrue(paths)
        for p in paths:
            self.assertTrue(os.path.exists(os.path.join(SKILL, p)), p)


if __name__ == "__main__":
    unittest.main()
