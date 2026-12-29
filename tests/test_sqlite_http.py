import http.client
import json
import threading
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory

from server import create_server
from security_core import SecurityCore
from sqlite_repository import SQLiteRecordRepository


class SQLiteHTTPTests(unittest.TestCase):

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        self.database = Path(directory.name) / "lab.sqlite3"
        self.server = None

        self.addCleanup(self.stop_server)
        self.start_server()

        self.alice = self.server.core.sessions.create("alice")
        self.bob = self.server.core.sessions.create("bob")

    def start_server(self):
        repository = SQLiteRecordRepository(self.database)

        core = SecurityCore(repository=repository)

        self.server = create_server(port=0, core=core)
        self.port = self.server.server_address[1]

        self.thread = threading.Thread(
            target=self.server.serve_forever,
            kwargs={"poll_interval": 0.05},
            daemon=True
        )
        self.thread.start()

    def stop_server(self):
        if self.server is not None:
            self.server.shutdown()
            self.thread.join(timeout=5)
            self.server.server_close()
            self.server = None

    def request(self, query, token=None):
        headers = {"Content-Type": "application/json"}

        if token is not None:
            headers["Authorization"] = f"Bearer {token}"

        connection = http.client.HTTPConnection(
            "127.0.0.1", self.port, timeout=5
        )

        try:
            connection.request(
                "POST", "/graphql",
                body=json.dumps({"query": query}),
                headers=headers
            )

            response = connection.getresponse()
            self.assertEqual(response.status, 200)

            return json.loads(response.read())

        finally:
            connection.close()

    def read(self, token=None):
        return self.request(
            '{ record(recordId: "workout-1") '
            '{ owner activity visibility } }',
            token
        )

    def change(self, token=None, visibility="PUBLIC"):
        query = (
            'mutation { changeVisibility('
            'recordId: "workout-1", '
            f'visibility: {visibility}) '
            '{ owner activity visibility } }'
        )

        return self.request(query, token)

    def assert_denied(self, result, field="record"):
        self.assertIsNone(result["data"][field])
        self.assertEqual(
            result["errors"][0]["message"],
            "Access denied"
        )

    def test_http_owner_record_allowed(self):
        result = self.read(self.alice)

        self.assertEqual(
            result["data"]["record"]["owner"], "alice"
        )

    def test_http_private_record_denials(self):
        self.assert_denied(self.read(self.bob))
        self.assert_denied(self.read())

    def test_http_friends_policy(self):
        self.change(self.alice, "FRIENDS")

        result = self.read(self.bob)

        self.assertEqual(
            result["data"]["record"]["visibility"],
            "friends"
        )

        self.assert_denied(self.read())

    def test_http_anonymous_public_access(self):
        self.change(self.alice, "PUBLIC")

        result = self.read()

        self.assertEqual(
            result["data"]["record"]["visibility"],
            "public"
        )

    def test_http_unauthorized_mutations_denied(self):
        self.assert_denied(
            self.change(self.bob), "changeVisibility"
        )
        self.assert_denied(
            self.change(), "changeVisibility"
        )

        repository = SQLiteRecordRepository(self.database)

        self.assertEqual(
            repository.get("workout-1")["visibility"],
            "private"
        )

    def test_http_invalid_mutation_preserves_record(self):
        result = self.change(self.alice, "UNKNOWN")

        self.assertIn("errors", result)

        repository = SQLiteRecordRepository(self.database)

        self.assertEqual(
            repository.get("workout-1")["visibility"],
            "private"
        )

    def test_recreated_server_preserves_privacy(self):
        self.change(self.alice, "FRIENDS")

        self.stop_server()
        self.start_server()

        token = self.server.core.sessions.create("bob")
        result = self.read(token)

        self.assertEqual(
            result["data"]["record"]["visibility"],
            "friends"
        )

        self.assert_denied(self.read())

    def test_recreated_server_rejects_old_session(self):
        self.change(self.alice, "PUBLIC")
        old_token = self.alice

        self.stop_server()
        self.start_server()

        self.assert_denied(self.read(old_token))

        result = self.read()

        self.assertEqual(
            result["data"]["record"]["visibility"],
            "public"
        )


    def test_multiple_mutations_preserve_database_after_restart(self):
        repository = SQLiteRecordRepository(self.database)
        original = repository.get("workout-1")

        result = self.request(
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

        reopened = SQLiteRecordRepository(self.database)

        self.assertEqual(
            reopened.get("workout-1"), original
        )

        self.stop_server()
        self.start_server()

        token = self.server.core.sessions.create("alice")
        result = self.read(token)

        self.assertEqual(
            result["data"]["record"], original
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
