import json
import subprocess
import sys
import tempfile
import unittest

from pathlib import Path
from audit_reader import MAX_LOG_BYTES


SCRIPT = Path(__file__).resolve().parent.parent.joinpath("audit_report.py")


class AuditReportTests(unittest.TestCase):

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)

        self.root = Path(temp.name)
        self.path = self.root / "audit.jsonl"

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            capture_output=True,
            text=True,
            timeout=10
        )

    def test_help(self):
        result = self.run_cli("--help")
        self.assertEqual(result.returncode, 0)

    def test_valid_report(self):
        self.path.write_text(json.dumps({
            "timestamp": "2026-12-26T08:00:00+00:00",
            "event": "profile_access",
            "outcome": "allowed"
        }))

        result = self.run_cli(str(self.path))
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout)["accepted"], 1)

    def test_invalid_record(self):
        self.path.write_text("invalid record")

        result = self.run_cli(str(self.path))
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout)["invalid"], 1)

    def test_missing_file(self):
        result = self.run_cli(str(self.path))
        self.assertEqual(result.returncode, 1)

    def test_oversized_file(self):
        self.path.write_bytes(b"x" * (MAX_LOG_BYTES + 1))

        result = self.run_cli(str(self.path))
        self.assertEqual(result.returncode, 1)

    def test_raw_content_not_exposed(self):
        self.path.write_text("SYNTHETIC_PRIVATE_VALUE")

        result = self.run_cli(str(self.path))
        self.assertNotIn("SYNTHETIC_PRIVATE_VALUE", result.stdout)
        self.assertNotIn("SYNTHETIC_PRIVATE_VALUE", result.stderr)
