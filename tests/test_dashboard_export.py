import tempfile
import unittest
from pathlib import Path
from dashboard_export import main


class DashboardExportTests(unittest.TestCase):

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.source = Path(temp.name) / "audit.jsonl"
        self.output = Path(temp.name) / "report.html"
        self.source.write_text(
            '{"timestamp":"2026-12-26T08:00:00+00:00",'
            '"event":"profile_access","outcome":"allowed"}\n'
        )

    def export(self):
        return main([str(self.source), "--output", str(self.output)])

    def test_valid_export(self):
        self.assertEqual(self.export(), 0)
        self.assertIn("Mad Hatter Edition", self.output.read_text())

    def test_private_permissions(self):
        self.assertEqual(self.export(), 0)
        self.assertEqual(self.output.stat().st_mode & 0o777, 0o600)

    def test_overwrite_rejected(self):
        self.output.write_text("Original")
        self.assertEqual(self.export(), 1)
        self.assertEqual(self.output.read_text(), "Original")

    def test_missing_input(self):
        self.source.unlink()
        self.assertEqual(self.export(), 1)
        self.assertFalse(self.output.exists())

    def test_invalid_extension(self):
        self.output = self.output.with_suffix(".txt")
        self.assertEqual(self.export(), 1)
        self.assertFalse(self.output.exists())

    def test_private_content_excluded(self):
        self.source.write_text('{"private":"SECRET_SAMPLE"}\n')
        self.assertEqual(self.export(), 0)
        self.assertNotIn("SECRET_SAMPLE", self.output.read_text())

    def test_empty_log(self):
        self.source.write_text("")
        self.assertEqual(self.export(), 0)
        self.assertIn("<strong>0</strong>", self.output.read_text())
