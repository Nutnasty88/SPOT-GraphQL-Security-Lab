import unittest

from pathlib import Path
from tempfile import TemporaryDirectory

from graphql_api import execute_query
from security_core import SecurityCore
from sqlite_repository import SQLiteRecordRepository


class SQLiteIntegrationTests(unittest.TestCase):

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        self.database = Path(directory.name) / "lab.sqlite3"

        self.repository = SQLiteRecordRepository(
            self.database
        )

        self.core = SecurityCore(
            repository=self.repository
        )

        self.alice = self.core.sessions.create("alice")
        self.bob = self.core.sessions.create("bob")
        self.charlie = self.core.sessions.create("charlie")

        self.original = self.repository.get("workout-1")

        self.query = (
            '{ record(recordId: "workout-1") '
            '{ owner activity visibility } }'
        )

    def read(self, token=None, core=None):
        return execute_query(
            self.core if core is None else core,
            self.query,
            token
        )

    def change(self, token=None, visibility="PUBLIC"):
        query = (
            'mutation { changeVisibility('
            'recordId: "workout-1", '
            f'visibility: {visibility}) '
            '{ owner activity visibility } }'
        )

        return execute_query(self.core, query, token)

    def assert_denied(self, result, field="record"):
        self.assertIsNone(result["data"][field])
        self.assertEqual(
            result["errors"][0]["message"],
            "Access denied"
        )

    def assert_persisted_unchanged(self):
        reopened = SQLiteRecordRepository(self.database)

        self.assertEqual(
            reopened.get("workout-1"), self.original
        )

    def test_owner_private_record_allowed(self):
        result = self.read(self.alice)

        self.assertEqual(
            result["data"]["record"]["owner"], "alice"
        )

    def test_private_record_access_denied(self):
        self.assert_denied(self.read(self.bob))
        self.assert_denied(self.read())

    def test_friends_visibility_policy(self):
        self.change(self.alice, "FRIENDS")

        result = self.read(self.bob)

        self.assertEqual(
            result["data"]["record"]["visibility"],
            "friends"
        )

        self.assert_denied(self.read(self.charlie))

    def test_anonymous_public_record_allowed(self):
        self.change(self.alice, "PUBLIC")

        result = self.read()

        self.assertEqual(
            result["data"]["record"]["visibility"],
            "public"
        )

    def test_non_owner_mutation_denied(self):
        self.assert_denied(
            self.change(self.bob), "changeVisibility"
        )

        self.assert_persisted_unchanged()

    def test_anonymous_mutation_denied(self):
        self.assert_denied(
            self.change(), "changeVisibility"
        )

        self.assert_persisted_unchanged()

    def test_owner_mutation_persists(self):
        result = self.change(self.alice, "FRIENDS")

        self.assertEqual(
            result["data"]["changeVisibility"]["visibility"],
            "friends"
        )

        reopened = SQLiteRecordRepository(self.database)
        record = reopened.get("workout-1")

        self.assertEqual(record["visibility"], "friends")
        self.assertEqual(record["owner"], "alice")
        self.assertEqual(record["activity"], "Running")

    def test_revoked_session_denied(self):
        self.change(self.alice, "PUBLIC")
        self.core.sessions.revoke(self.bob)

        self.assert_denied(self.read(self.bob))

    def test_new_core_preserves_records_not_sessions(self):
        self.change(self.alice, "PUBLIC")

        restarted = SecurityCore(
            repository=SQLiteRecordRepository(self.database)
        )

        self.assert_denied(
            self.read(self.alice, core=restarted)
        )

        new_token = restarted.sessions.create("alice")
        result = self.read(new_token, core=restarted)

        self.assertEqual(
            result["data"]["record"]["visibility"],
            "public"
        )

    def test_invalid_mutation_preserves_database(self):
        result = self.change(self.alice, "UNKNOWN")

        self.assertIn("errors", result)
        self.assert_persisted_unchanged()


    def test_multiple_mutations_preserve_database(self):
        result = execute_query(
            self.core,
            """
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
            """,
            self.alice
        )

        self.assertIsNone(result.get("data"))
        self.assertEqual(
            result["errors"][0]["message"],
            "Invalid request"
        )
        self.assertTrue(
            result["errors"][0]["extensions"]["reference"]
        )
        self.assert_persisted_unchanged()


if __name__ == "__main__":
    unittest.main(verbosity=2)
