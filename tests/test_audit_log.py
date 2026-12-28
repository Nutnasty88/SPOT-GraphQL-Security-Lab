import json
import unittest

from datetime import datetime, timedelta

from audit_log import record_event
from graphql_api import execute_query
from security_core import SecurityCore


class AuditLogTests(unittest.TestCase):

    def setUp(self):
        self.core = SecurityCore()
        self.alice = self.core.sessions.create("alice")
        self.bob = self.core.sessions.create("bob")

        self.record_query = (
            '{ record(recordId: "workout-1") { owner } }'
        )

        self.mutation = (
            'mutation { changeVisibility('
            'recordId: "workout-1", visibility: PUBLIC) '
            '{ visibility } }'
        )

    def capture(self, query, token=None):
        with self.assertLogs(
            "spot.security.audit", level="INFO"
        ) as logs:
            result = execute_query(
                self.core, query, token
            )

        self.assertEqual(len(logs.records), 1)

        event = json.loads(logs.records[0].getMessage())
        return result, event

    def assert_event(self, event, name, outcome):
        self.assertEqual(event["event"], name)
        self.assertEqual(event["outcome"], outcome)

    def test_allowed_profile_confidentiality(self):
        _, event = self.capture(
            "{ me { username } }", self.alice
        )

        self.assert_event(
            event, "profile_access", "allowed"
        )

        self.assertEqual(
            set(event), {"timestamp", "event", "outcome"}
        )

        serialized = json.dumps(event)

        self.assertNotIn(self.alice, serialized)
        self.assertNotIn("alice", serialized)
        self.assertNotIn("username", serialized)

    def test_denied_profile_reference_correlation(self):
        result, event = self.capture(
            "{ me { username } }"
        )

        self.assert_event(
            event, "profile_access", "denied"
        )

        self.assertEqual(
            event["reference"],
            result["errors"][0]["extensions"]["reference"]
        )

    def test_allowed_record_event(self):
        _, event = self.capture(
            self.record_query, self.alice
        )

        self.assert_event(event, "record_read", "allowed")
        self.assertNotIn(
            "workout-1", json.dumps(event)
        )

    def test_denied_record_event(self):
        _, event = self.capture(
            self.record_query, self.bob
        )

        self.assert_event(event, "record_read", "denied")

    def test_allowed_mutation_event(self):
        _, event = self.capture(
            self.mutation, self.alice
        )

        self.assert_event(
            event, "visibility_change", "allowed"
        )

    def test_denied_mutation_event(self):
        _, event = self.capture(
            self.mutation, self.bob
        )

        self.assert_event(
            event, "visibility_change", "denied"
        )

    def test_utc_timestamp(self):
        _, event = self.capture(
            "{ me { username } }", self.alice
        )

        timestamp = datetime.fromisoformat(event["timestamp"])

        self.assertEqual(
            timestamp.utcoffset(), timedelta(0)
        )

    def test_invalid_event_rejected(self):
        with self.assertRaises(ValueError):
            record_event("unknown_event", "allowed")

    def test_invalid_outcome_rejected(self):
        with self.assertRaises(ValueError):
            record_event("profile_access", "unknown")

    def test_invalid_reference_rejected(self):
        with self.assertRaises(ValueError):
            record_event(
                "profile_access",
                "denied",
                reference="INVALID_REFERENCE"
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
