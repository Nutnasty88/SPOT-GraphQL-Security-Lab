import json
import tempfile
import unittest

from pathlib import Path
from audit_reader import (
    summarize_jsonl,
    summarize_audit_file,
    MAX_LOG_BYTES
)


class AuditReaderTests(unittest.TestCase):

    def setUp(self):
        self.raw = json.dumps({
            "timestamp": "2026-12-26T08:00:00+00:00",
            "event": "profile_access",
            "outcome": "allowed"
        }).encode()

    def test_valid_record(self):
        result = summarize_jsonl(self.raw)
        self.assertEqual(result["accepted"], 1)

    def test_multiple_records(self):
        result = summarize_jsonl(self.raw + b"\n" + self.raw)
        self.assertEqual(result["accepted"], 2)

    def test_empty_input(self):
        result = summarize_jsonl(b"")
        self.assertEqual(result["accepted"], 0)

    def test_blank_lines_ignored(self):
        result = summarize_jsonl(self.raw + b"\n\n")
        self.assertEqual(result["invalid"], 0)

    def test_malformed_json(self):
        result = summarize_jsonl(b"invalid json")
        self.assertEqual(result["invalid"], 1)

    def test_invalid_utf8(self):
        result = summarize_jsonl(b"\xff\xfe")
        self.assertEqual(result["invalid"], 1)

    def test_oversized_input(self):
        with self.assertRaises(ValueError):
            summarize_jsonl(b"x" * (MAX_LOG_BYTES + 1))

    def test_local_file(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "audit.jsonl"
            path.write_bytes(self.raw)

            result = summarize_audit_file(path)
            self.assertEqual(result["accepted"], 1)

    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                summarize_audit_file(Path(temp) / "missing")
