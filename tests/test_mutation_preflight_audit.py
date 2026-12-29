import json
import unittest

from audit_log import record_event
from audit_validation import valid_audit_entry
from audit_summary import summarize_validated_events
from audit_dashboard import render_dashboard
from graphql_api import execute_query
from security_core import SecurityCore


class MutationPreflightAuditTests(unittest.TestCase):

    def setUp(self):
        self.core = SecurityCore()
        self.token = self.core.sessions.create("alice")

        self.query = """
            mutation {
                first: changeVisibility(
                    recordId: "workout-1"
                    visibility: PUBLIC
                ) { visibility }

                second: changeVisibility(
                    recordId: "workout-1"
                    visibility: FRIENDS
                ) { visibility }
            }
        """

    def capture(self, query):
        with self.assertLogs(
            "spot.security.audit", level="INFO"
        ) as logs:
            result = execute_query(
                self.core, query, self.token
            )

        self.assertEqual(len(logs.records), 1)
        entry = json.loads(
            logs.records[0].getMessage()
        )
        return result, entry

    def test_rejected_mutation_audit_and_reference(self):
        result, entry = self.capture(self.query)

        self.assertEqual(
            entry["event"], "mutation_preflight"
        )
        self.assertEqual(entry["outcome"], "rejected")

        self.assertEqual(
            entry["reference"],
            result["errors"][0]["extensions"]["reference"]
        )

        self.assertEqual(
            set(entry),
            {"timestamp", "event", "outcome", "reference"}
        )
        self.assertTrue(valid_audit_entry(entry))

        serialized = json.dumps(entry)

        for sensitive in (
            self.token,
            "alice",
            "workout-1",
            "changeVisibility",
            "PUBLIC",
            "FRIENDS"
        ):
            self.assertFalse(sensitive in serialized)

    def test_repeated_rejections_use_distinct_references(self):
        _, first = self.capture(self.query)
        _, second = self.capture(self.query)

        self.assertNotEqual(
            first["reference"], second["reference"]
        )

    def test_successful_mutation_keeps_existing_audit_event(self):
        result, entry = self.capture(
            """
            mutation {
                changeVisibility(
                    recordId: "workout-1"
                    visibility: PUBLIC
                ) { visibility }
            }
            """
        )

        self.assertNotIn("errors", result)
        self.assertEqual(entry["event"], "visibility_change")
        self.assertEqual(entry["outcome"], "allowed")

    def test_malformed_document_has_no_preflight_event(self):
        with self.assertNoLogs("spot.security.audit"):
            result = execute_query(
                self.core, "mutation {", self.token
            )

        self.assertIn("errors", result)

    def test_queries_do_not_emit_preflight_event(self):
        with self.assertNoLogs("spot.security.audit"):
            result = execute_query(
                self.core, "{ health service }", self.token
            )

        self.assertNotIn("errors", result)

    def test_audit_summary_and_dashboard_compatibility(self):
        reference = "a" * 32

        with self.assertLogs("spot.security.audit") as logs:
            record_event(
                "mutation_preflight",
                "rejected",
                reference=reference
            )

        entry = json.loads(logs.records[0].getMessage())

        historical = {
            "timestamp": "2026-12-29T08:00:00+00:00",
            "event": "profile_access",
            "outcome": "allowed"
        }

        report = summarize_validated_events(
            [entry, historical]
        )

        self.assertEqual(report["accepted"], 2)
        self.assertEqual(report["invalid"], 0)
        self.assertEqual(
            report["events"]["mutation_preflight"]["rejected"],
            1
        )

        dashboard = render_dashboard(report)

        self.assertIn("Mutation Preflight", dashboard)
        self.assertNotIn(reference, dashboard)


if __name__ == "__main__":
    unittest.main()
