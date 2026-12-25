import unittest

from graphql_api import execute_query
from security_core import SecurityCore


class GraphQLAPITests(unittest.TestCase):

    def setUp(self):
        self.core = SecurityCore()
        self.token = self.core.sessions.create("alice")

    def test_authenticated_profile(self):
        result = execute_query(
            self.core,
            "{ me { username } }",
            self.token
        )

        self.assertEqual(
            result["data"]["me"]["username"], "alice"
        )
        self.assertNotIn("errors", result)

    def test_anonymous_profile_denied(self):
        result = execute_query(
            self.core,
            "{ me { username } }"
        )

        self.assertIsNone(result["data"]["me"])
        self.assertEqual(
            result["errors"][0]["message"],
            "Access denied"
        )

    def test_revoked_session_denied(self):
        self.core.sessions.revoke(self.token)

        result = execute_query(
            self.core,
            "{ me { username } }",
            self.token
        )

        self.assertIsNone(result["data"]["me"])
        self.assertIn("errors", result)

    def test_public_health_query(self):
        result = execute_query(
            self.core,
            "{ health }"
        )

        self.assertEqual(result["data"]["health"], "ok")


if __name__ == "__main__":
    unittest.main(verbosity=2)
