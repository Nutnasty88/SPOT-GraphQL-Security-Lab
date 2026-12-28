import json
import unittest

from audit_log import record_event
from audit_summary import summarize_validated_events


class AuditIntegrationTests(unittest.TestCase):

    def setUp(self):
        self.entry = {
            "timestamp": "2026-12-26T08:00:00+00:00",
            "event": "profile_access",
            "outcome": "allowed"
        }

    def test_valid_entry_counted(self):
        result = summarize_validated_events([self.entry])
        self.assertEqual(result["accepted"], 1)

    def test_invalid_timestamp_excluded(self):
        self.entry["timestamp"] = "invalid"
        result = summarize_validated_events([self.entry])
        self.assertEqual(result["invalid"], 1)

    def test_unexpected_field_excluded(self):
        self.entry["private"] = "synthetic private value"
        result = summarize_validated_events([self.entry])
        self.assertEqual(result["invalid"], 1)
        self.assertNotIn("synthetic private value", str(result))

    def test_invalid_reference_excluded(self):
        self.entry["reference"] = "bad"
        result = summarize_validated_events([self.entry])
        self.assertEqual(result["invalid"], 1)

    def test_valid_reference_not_exposed(self):
        self.entry["reference"] = "a" * 32
        result = summarize_validated_events([self.entry])
        self.assertEqual(result["accepted"], 1)
        self.assertNotIn("a" * 32, str(result))

    def test_mixed_records(self):
        result = summarize_validated_events([
            self.entry, None, {}, self.entry
        ])
        self.assertEqual(result["accepted"], 2)
        self.assertEqual(result["invalid"], 2)

    def test_actual_audit_event(self):
        with self.assertLogs("spot.security.audit") as logs:
            record_event("profile_access", "allowed")

        entry = json.loads(logs.records[0].getMessage())
        result = summarize_validated_events([entry])

        self.assertEqual(result["accepted"], 1)
        self.assertEqual(result["invalid"], 0)
