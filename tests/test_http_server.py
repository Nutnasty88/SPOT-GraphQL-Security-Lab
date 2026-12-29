import http.client
import json
import threading
import unittest

from server import create_server


class HTTPServerTests(unittest.TestCase):

    def setUp(self):
        self.server = create_server(port=0)
        self.port = self.server.server_address[1]

        self.thread = threading.Thread(
            target=self.server.serve_forever,
            kwargs={"poll_interval": 0.05},
            daemon=True
        )
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.thread.join(timeout=5)
        self.server.server_close()

    def request(self, query, path="/graphql", authorization=None):
        connection = http.client.HTTPConnection(
            "127.0.0.1",
            self.port,
            timeout=5
        )

        headers = {"Content-Type": "application/json"}

        if authorization is not None:
            headers["Authorization"] = authorization

        try:
            connection.request(
                "POST",
                path,
                body=json.dumps({"query": query}),
                headers=headers
            )

            response = connection.getresponse()
            return response.status, response.read()

        finally:
            connection.close()

    def test_health_query(self):
        status, body = self.request("{ health }")

        self.assertEqual(status, 200)
        self.assertEqual(
            json.loads(body)["data"]["health"], "ok"
        )

    def test_service_query(self):
        status, body = self.request("{ service }")

        self.assertEqual(status, 200)
        self.assertEqual(
            json.loads(body)["data"]["service"],
            "SPOT GraphQL Lab"
        )

    def test_authenticated_profile(self):
        token = self.server.core.sessions.create("alice")

        status, body = self.request(
            "{ me { username } }",
            authorization=f"Bearer {token}"
        )

        self.assertEqual(status, 200)
        self.assertEqual(
            json.loads(body)["data"]["me"]["username"],
            "alice"
        )

    def test_anonymous_profile_denied(self):
        status, body = self.request("{ me { username } }")
        result = json.loads(body)

        self.assertEqual(status, 200)
        self.assertIsNone(result["data"]["me"])
        self.assertEqual(
            result["errors"][0]["message"],
            "Access denied"
        )

    def test_revoked_session_denied(self):
        token = self.server.core.sessions.create("alice")
        self.server.core.sessions.revoke(token)

        status, body = self.request(
            "{ me { username } }",
            authorization=f"Bearer {token}"
        )

        result = json.loads(body)

        self.assertEqual(status, 200)
        self.assertIsNone(result["data"]["me"])
        self.assertIn("errors", result)

    def test_malformed_authorization_denied(self):
        status, _ = self.request(
            "{ health }",
            authorization="Bearer"
        )

        self.assertEqual(status, 400)

    def read_workout(self, token=None):
        authorization = (
            f"Bearer {token}" if token is not None else None
        )

        status, body = self.request(
            '{ record(recordId: "workout-1") '
            '{ owner activity visibility } }',
            authorization=authorization
        )

        self.assertEqual(status, 200)
        return json.loads(body)

    def assert_record_denied(self, result):
        self.assertIsNone(result["data"]["record"])
        self.assertEqual(
            result["errors"][0]["message"],
            "Access denied"
        )

    def configure_visibility(self, visibility):
        core = self.server.core
        owner = core.sessions.create("alice")

        result = core.change_visibility(
            owner, "workout-1", visibility
        )
        self.assertEqual(
            result["data"]["visibility"], visibility
        )

    def test_record_owner_access(self):
        token = self.server.core.sessions.create("alice")
        result = self.read_workout(token)
        self.assertEqual(
            result["data"]["record"]["owner"], "alice"
        )

    def test_record_private_denials(self):
        token = self.server.core.sessions.create("bob")
        self.assert_record_denied(self.read_workout(token))
        self.assert_record_denied(self.read_workout())

    def test_record_friends_policy(self):
        self.configure_visibility("friends")
        sessions = self.server.core.sessions
        bob = sessions.create("bob")
        charlie = sessions.create("charlie")

        result = self.read_workout(bob)
        self.assertEqual(
            result["data"]["record"]["visibility"],
            "friends"
        )
        self.assert_record_denied(self.read_workout(charlie))

    def test_record_anonymous_public(self):
        self.configure_visibility("public")
        result = self.read_workout()
        self.assertEqual(
            result["data"]["record"]["visibility"],
            "public"
        )

    def test_record_revoked_session_denied(self):
        self.configure_visibility("public")
        sessions = self.server.core.sessions
        token = sessions.create("bob")
        sessions.revoke(token)
        self.assert_record_denied(self.read_workout(token))

    def test_record_expired_session_denied(self):
        self.configure_visibility("public")
        sessions = self.server.core.sessions

        now = [100.0]
        sessions.clock = lambda: now[0]

        token = sessions.create("bob")
        now[0] += sessions.ttl
        self.assert_record_denied(self.read_workout(token))

    def change_workout(self, token=None, visibility="PUBLIC"):
        authorization = (
            f"Bearer {token}" if token is not None else None
        )

        query = (
            'mutation { changeVisibility('
            'recordId: "workout-1", '
            f'visibility: {visibility}) '
            '{ owner activity visibility } }'
        )

        status, body = self.request(
            query, authorization=authorization
        )

        self.assertEqual(status, 200)
        return json.loads(body)

    def assert_mutation_denied(self, token):
        original = dict(
            self.server.core.repository.get("workout-1")
        )

        result = self.change_workout(token)

        self.assertIsNone(
            result["data"]["changeVisibility"]
        )
        self.assertEqual(
            result["errors"][0]["message"],
            "Access denied"
        )
        self.assertEqual(
            self.server.core.repository.get("workout-1"),
            original
        )

    def test_mutation_owner_allowed(self):
        core = self.server.core
        original = dict(core.repository.get("workout-1"))
        token = core.sessions.create("alice")

        result = self.change_workout(token)
        updated = result["data"]["changeVisibility"]

        self.assertEqual(updated["visibility"], "public")
        self.assertEqual(updated["owner"], original["owner"])
        self.assertEqual(
            updated["activity"], original["activity"]
        )

    def test_mutation_unauthorized_denied(self):
        bob = self.server.core.sessions.create("bob")
        self.assert_mutation_denied(bob)
        self.assert_mutation_denied(None)

    def test_mutation_revoked_denied(self):
        sessions = self.server.core.sessions
        token = sessions.create("alice")
        sessions.revoke(token)
        self.assert_mutation_denied(token)

    def test_mutation_expired_denied(self):
        sessions = self.server.core.sessions
        now = [100.0]
        sessions.clock = lambda: now[0]

        token = sessions.create("alice")
        now[0] += sessions.ttl

        self.assert_mutation_denied(token)

    def test_mutation_invalid_visibility(self):
        core = self.server.core
        original = dict(core.repository.get("workout-1"))
        token = core.sessions.create("alice")

        result = self.change_workout(token, "UNKNOWN")

        self.assertIn("errors", result)
        self.assertEqual(
            core.repository.get("workout-1"), original
        )

    def test_mutation_read_policy_transition(self):
        token = self.server.core.sessions.create("alice")

        self.change_workout(token, "PUBLIC")
        result = self.read_workout()

        self.assertEqual(
            result["data"]["record"]["visibility"],
            "public"
        )

        self.change_workout(token, "PRIVATE")
        self.assert_record_denied(self.read_workout())

    def test_unknown_route(self):
        status, _ = self.request(
            "{ health }", path="/unknown"
        )

        self.assertEqual(status, 404)


    def test_http_multiple_mutations_rejected(self):
        core = self.server.core
        token = core.sessions.create("alice")
        original = core.repository.get("workout-1")

        status, body = self.request(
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
            authorization=f"Bearer {token}"
        )

        result = json.loads(body)

        self.assertEqual(status, 200)
        self.assertIsNone(result.get("data"))
        self.assertEqual(
            result["errors"][0]["message"],
            "Invalid request"
        )
        self.assertTrue(
            result["errors"][0]["extensions"]["reference"]
        )
        self.assertEqual(
            core.repository.get("workout-1"), original
        )


    def test_http_mutation_preflight_audit_correlation(self):
        core = self.server.core
        token = core.sessions.create("alice")
        original = core.repository.get("workout-1")

        with self.assertLogs(
            "spot.security.audit", level="INFO"
        ) as logs:

            status, body = self.request(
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
                authorization=f"Bearer {token}"
            )

        result = json.loads(body)

        self.assertEqual(status, 200)
        self.assertIsNone(result.get("data"))
        self.assertEqual(
            result["errors"][0]["message"],
            "Invalid request"
        )

        self.assertEqual(len(logs.records), 1)

        entry = json.loads(
            logs.records[0].getMessage()
        )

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

        serialized = json.dumps(entry)

        for sensitive in (
            token,
            "alice",
            "workout-1",
            "changeVisibility"
        ):
            self.assertFalse(sensitive in serialized)

        self.assertEqual(
            core.repository.get("workout-1"), original
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
