import unittest

from graphql_api import execute_query
from security_core import SecurityCore


class MutationAuthorizationTests(unittest.TestCase):

    def setUp(self):
        self.core = SecurityCore()
        self.alice = self.core.sessions.create("alice")
        self.bob = self.core.sessions.create("bob")

        self.original = dict(
            self.core.repository.get("workout-1")
        )

    def change(self, token=None, visibility="PUBLIC"):
        query = (
            'mutation { changeVisibility('
            'recordId: "workout-1", '
            f'visibility: {visibility}) '
            '{ owner activity visibility } }'
        )

        return execute_query(
            self.core, query, token
        )

    def assert_unchanged(self):
        self.assertEqual(
            self.core.repository.get("workout-1"),
            self.original
        )

    def assert_denied(self, result):
        self.assertIsNone(
            result["data"]["changeVisibility"]
        )
        self.assertEqual(
            result["errors"][0]["message"],
            "Access denied"
        )
        self.assertTrue(
            result["errors"][0]["extensions"]["reference"]
        )
        self.assert_unchanged()

    def test_owner_mutation_allowed(self):
        result = self.change(self.alice)

        self.assertEqual(
            result["data"]["changeVisibility"]["visibility"],
            "public"
        )

    def test_non_owner_mutation_denied(self):
        self.assert_denied(self.change(self.bob))

    def test_anonymous_mutation_denied(self):
        self.assert_denied(self.change())

    def test_revoked_session_mutation_denied(self):
        self.core.sessions.revoke(self.alice)
        self.assert_denied(self.change(self.alice))

    def test_expired_session_mutation_denied(self):
        now = [100.0]
        sessions = self.core.sessions
        sessions.clock = lambda: now[0]

        token = sessions.create("alice")
        now[0] += sessions.ttl

        self.assert_denied(self.change(token))

    def test_invalid_visibility_rejected(self):
        result = self.change(
            self.alice, visibility="UNKNOWN"
        )

        self.assertIn("errors", result)
        self.assert_unchanged()

    def test_owner_and_activity_preserved(self):
        self.change(self.alice)

        updated = self.core.repository.get("workout-1")

        self.assertEqual(
            updated["owner"], self.original["owner"]
        )
        self.assertEqual(
            updated["activity"], self.original["activity"]
        )
        self.assertEqual(updated["visibility"], "public")

    def test_mutation_updates_read_policy(self):
        self.change(self.alice)

        result = execute_query(
            self.core,
            '{ record(recordId: "workout-1") { visibility } }'
        )

        self.assertEqual(
            result["data"]["record"]["visibility"],
            "public"
        )

        self.change(self.alice, visibility="PRIVATE")

        result = execute_query(
            self.core,
            '{ record(recordId: "workout-1") { visibility } }'
        )

        self.assertIsNone(result["data"]["record"])
        self.assertIn("errors", result)


if __name__ == "__main__":
    unittest.main(verbosity=2)
