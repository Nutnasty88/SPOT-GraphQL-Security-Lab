import json
import unittest

from unittest.mock import patch
from graphql_api import execute_query
from security_core import SecurityCore


class GraphQLErrorTests(unittest.TestCase):

    def setUp(self):
        self.core = SecurityCore()
        self.token = self.core.sessions.create("alice")

    def test_success_response_preserved(self):
        result = execute_query(self.core, "{ health }")

        self.assertEqual(result["data"]["health"], "ok")
        self.assertNotIn("errors", result)

    def test_syntax_error_sanitized(self):
        result = execute_query(self.core, "{")

        self.assertEqual(
            result["errors"][0]["message"],
            "Invalid request"
        )

    def test_validation_error_sanitized(self):
        result = execute_query(
            self.core, "{ unknownField }"
        )

        self.assertEqual(
            result["errors"][0]["message"],
            "Invalid request"
        )
        self.assertNotIn(
            "unknownField", json.dumps(result)
        )

    def test_internal_exception_sanitized(self):
        with patch.object(
            self.core,
            "read_record",
            side_effect=RuntimeError("SYNTHETIC_SECRET")
        ):
            result = execute_query(
                self.core,
                '{ record(recordId: "workout-1") { owner } }',
                self.token
            )

        self.assertIsNone(result["data"]["record"])
        self.assertEqual(
            result["errors"][0]["message"],
            "Internal server error"
        )
        self.assertNotIn(
            "SYNTHETIC_SECRET", json.dumps(result)
        )

    def test_access_denial_preserved(self):
        result = execute_query(
            self.core, "{ me { username } }"
        )

        self.assertEqual(
            result["errors"][0]["message"],
            "Access denied"
        )

    def test_error_reference_present(self):
        result = execute_query(
            self.core, "{ me { username } }"
        )

        reference = result["errors"][0]["extensions"]["reference"]

        self.assertRegex(reference, r"^[0-9a-f]{32}$")

    def test_error_references_unique(self):
        first = execute_query(
            self.core, "{ me { username } }"
        )

        second = execute_query(
            self.core, "{ me { username } }"
        )

        self.assertNotEqual(
            first["errors"][0]["extensions"]["reference"],
            second["errors"][0]["extensions"]["reference"]
        )

    def test_partial_data_and_error_path_preserved(self):
        result = execute_query(
            self.core, "{ health me { username } }"
        )

        self.assertEqual(result["data"]["health"], "ok")
        self.assertIsNone(result["data"]["me"])

        error = result["errors"][0]

        self.assertEqual(error["path"], ["me"])
        self.assertEqual(
            set(error), {"message", "extensions", "path"}
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
