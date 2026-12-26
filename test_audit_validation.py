import unittest
from audit_validation import valid_audit_entry


class AuditValidationTests(unittest.TestCase):

    def setUp(self):
        self.entry = {
            "timestamp": "2026-12-26T08:00:00+00:00",
            "event": "profile_access",
            "outcome": "allowed"
        }

    def test_valid_entry(self):
        self.assertTrue(valid_audit_entry(self.entry))

    def test_valid_reference(self):
        self.entry["reference"] = "a" * 32
        self.assertTrue(valid_audit_entry(self.entry))

    def test_missing_timestamp(self):
        del self.entry["timestamp"]
        self.assertFalse(valid_audit_entry(self.entry))

    def test_invalid_timestamp(self):
        self.entry["timestamp"] = "invalid"
        self.assertFalse(valid_audit_entry(self.entry))

    def test_missing_timezone(self):
        self.entry["timestamp"] = "2026-12-26T08:00:00"
        self.assertFalse(valid_audit_entry(self.entry))

    def test_non_utc_timestamp(self):
        self.entry["timestamp"] = "2026-12-26T08:00:00-08:00"
        self.assertFalse(valid_audit_entry(self.entry))

    def test_invalid_reference(self):
        self.entry["reference"] = "invalid"
        self.assertFalse(valid_audit_entry(self.entry))

    def test_unexpected_fields_rejected(self):
        self.entry["private"] = "synthetic private information"
        self.assertFalse(valid_audit_entry(self.entry))

    def test_invalid_event(self):
        self.entry["event"] = "unknown"
        self.assertFalse(valid_audit_entry(self.entry))

    def test_invalid_outcome(self):
        self.entry["outcome"] = "unknown"
        self.assertFalse(valid_audit_entry(self.entry))

    def test_non_dictionary_rejected(self):
        self.assertFalse(valid_audit_entry(None))
