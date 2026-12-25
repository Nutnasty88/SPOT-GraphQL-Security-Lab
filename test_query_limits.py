import unittest

from unittest.mock import patch
from graphql import GraphQLError

from graphql_api import execute_query
from security_core import SecurityCore
from query_limits import prepare_document, MAX_QUERY_BYTES


class QueryLimitTests(unittest.TestCase):

    def setUp(self):
        self.core = SecurityCore()

    def test_normal_query_allowed(self):
        document = prepare_document("{ health }")
        self.assertEqual(len(document.definitions), 1)

    def test_exact_byte_limit_allowed(self):
        query = "{ health }".ljust(MAX_QUERY_BYTES)
        document = prepare_document(query)

        self.assertEqual(len(document.definitions), 1)

    def test_above_byte_limit_rejected(self):
        query = "{ health }".ljust(MAX_QUERY_BYTES + 1)

        with self.assertRaises(GraphQLError):
            prepare_document(query)

    def test_parser_token_budget(self):
        with patch("query_limits.MAX_QUERY_TOKENS", 2):
            with self.assertRaises(GraphQLError):
                prepare_document("{ health }")

    def test_field_budget(self):
        with patch("query_limits.MAX_FIELDS", 1):
            prepare_document("{ health }")

            with self.assertRaises(GraphQLError):
                prepare_document("{ health service }")

    def test_depth_budget(self):
        with patch("query_limits.MAX_DEPTH", 1):
            prepare_document("{ health }")

            with self.assertRaises(GraphQLError):
                prepare_document("{ me { username } }")

    def test_multiple_operations_rejected(self):
        with self.assertRaises(GraphQLError):
            prepare_document(
                "query A { health } query B { service }"
            )

    def test_fragments_rejected(self):
        with self.assertRaises(GraphQLError):
            prepare_document(
                "{ ... on Query { health } }"
            )

    def test_rejected_query_does_not_execute_resolver(self):
        with patch("query_limits.MAX_FIELDS", 1):
            with patch.object(
                self.core.sessions, "validate"
            ) as resolver:
                result = execute_query(
                    self.core,
                    "{ health me { username } }"
                )

        resolver.assert_not_called()
        self.assertEqual(
            result["errors"][0]["message"],
            "Invalid request"
        )

    def test_rejected_mutation_preserves_record(self):
        original = dict(self.core.repository.get("workout-1"))
        token = self.core.sessions.create("alice")

        query = (
            'mutation { changeVisibility('
            'recordId: "workout-1", visibility: PUBLIC) '
            '{ visibility } }'
        )

        with patch("query_limits.MAX_FIELDS", 1):
            result = execute_query(
                self.core, query, token
            )

        self.assertIn("errors", result)
        self.assertEqual(
            self.core.repository.get("workout-1"), original
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
