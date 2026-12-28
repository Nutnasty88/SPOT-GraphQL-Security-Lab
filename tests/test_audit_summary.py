import unittest
from audit_summary import summarize_events


class AuditSummaryTests(unittest.TestCase):

    def test_empty_summary(self):
        result = summarize_events([])

        self.assertEqual(result["accepted"], 0)
        self.assertEqual(result["invalid"], 0)

    def test_allowed_events_counted(self):
        result = summarize_events([
            {"event": "profile_access", "outcome": "allowed"},
            {"event": "profile_access", "outcome": "allowed"}
        ])

        self.assertEqual(result["accepted"], 2)
        self.assertEqual(
            result["events"]["profile_access"]["allowed"], 2
        )

    def test_denied_event_counted(self):
        result = summarize_events([
            {"event": "record_read", "outcome": "denied"}
        ])

        self.assertEqual(
            result["events"]["record_read"]["denied"], 1
        )

    def test_invalid_event_excluded(self):
        result = summarize_events([
            {"event": "unknown", "outcome": "allowed"}
        ])

        self.assertEqual(result["invalid"], 1)
        self.assertEqual(result["accepted"], 0)

    def test_invalid_outcome_excluded(self):
        result = summarize_events([
            {"event": "record_read", "outcome": "unknown"}
        ])

        self.assertEqual(result["invalid"], 1)

    def test_malformed_entries_excluded(self):
        result = summarize_events([None, "", {}, []])

        self.assertEqual(result["invalid"], 4)

    def test_private_fields_not_returned(self):
        result = summarize_events([
            {
                "event": "profile_access",
                "outcome": "allowed",
                "private": "SYNTHETIC_PRIVATE_VALUE"
            }
        ])

        self.assertNotIn("SYNTHETIC_PRIVATE_VALUE", str(result))
