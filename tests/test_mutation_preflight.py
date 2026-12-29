import unittest
from unittest.mock import patch

from graphql_api import execute_query
from security_core import SecurityCore


class MutationPreflightTests(unittest.TestCase):

    def setUp(self):
        self.core = SecurityCore()
        self.token = self.core.sessions.create("alice")
        self.original = dict(
            self.core.repository.get("workout-1")
        )

    def assert_rejected_without_write(self, query):
        with patch.object(
            self.core,
            "change_visibility",
            wraps=self.core.change_visibility
        ) as mutation:

            result = execute_query(
                self.core, query, self.token
            )

        self.assertEqual(mutation.call_count, 0)

        self.assertIn("errors", result)
        self.assertEqual(
            result["errors"][0]["message"],
            "Invalid request"
        )
        self.assertTrue(
            result["errors"][0]["extensions"]["reference"]
        )
        self.assertIsNone(result.get("data"))

        self.assertEqual(
            self.core.repository.get("workout-1"),
            self.original
        )

    def test_single_mutation_allowed(self):
        result = execute_query(
            self.core,
            '''
            mutation {
                changeVisibility(
                    recordId: "workout-1"
                    visibility: PUBLIC
                ) {
                    owner
                    activity
                    visibility
                }
            }
            ''',
            self.token
        )

        self.assertNotIn("errors", result)
        self.assertEqual(
            result["data"]["changeVisibility"]["visibility"],
            "public"
        )

    def test_multiple_aliased_mutations_rejected(self):
        self.assert_rejected_without_write(
            '''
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
            '''
        )

    def test_repeated_mutation_fields_rejected(self):
        self.assert_rejected_without_write(
            '''
            mutation {
                changeVisibility(
                    recordId: "workout-1"
                    visibility: PUBLIC
                ) { visibility }

                changeVisibility(
                    recordId: "workout-1"
                    visibility: PUBLIC
                ) { visibility }
            }
            '''
        )

    def test_skipped_mutation_still_counts(self):
        self.assert_rejected_without_write(
            '''
            mutation {
                first: changeVisibility(
                    recordId: "workout-1"
                    visibility: PUBLIC
                ) { visibility }

                second: changeVisibility(
                    recordId: "workout-1"
                    visibility: FRIENDS
                ) @skip(if: true) { visibility }
            }
            '''
        )

    def test_multiple_query_fields_allowed(self):
        result = execute_query(
            self.core,
            "{ health service }"
        )

        self.assertNotIn("errors", result)
        self.assertEqual(
            result["data"]["health"], "ok"
        )


    def test_named_aliased_mutation_allowed(self):
        result = execute_query(
            self.core,
            """
            mutation UpdateVisibility {
                update: changeVisibility(
                    recordId: "workout-1"
                    visibility: FRIENDS
                ) { visibility }
            }
            """,
            self.token
        )

        self.assertNotIn("errors", result)
        self.assertEqual(
            result["data"]["update"]["visibility"],
            "friends"
        )

    def test_single_skipped_mutation_preserves_record(self):
        result = execute_query(
            self.core,
            """
            mutation {
                changeVisibility(
                    recordId: "workout-1"
                    visibility: PUBLIC
                ) @skip(if: true) { visibility }
            }
            """,
            self.token
        )

        self.assertNotIn("errors", result)
        self.assertEqual(result["data"], {})
        self.assertEqual(
            self.core.repository.get("workout-1"),
            self.original
        )

    def test_mutation_metadata_field_counts_toward_limit(self):
        self.assert_rejected_without_write(
            """
            mutation {
                __typename
                changeVisibility(
                    recordId: "workout-1"
                    visibility: PUBLIC
                ) { visibility }
            }
            """
        )

    def test_single_mutation_metadata_field_allowed(self):
        result = execute_query(
            self.core,
            "mutation { __typename }",
            self.token
        )

        self.assertNotIn("errors", result)
        self.assertEqual(
            result["data"]["__typename"], "Mutation"
        )
        self.assertEqual(
            self.core.repository.get("workout-1"),
            self.original
        )


if __name__ == "__main__":
    unittest.main()
