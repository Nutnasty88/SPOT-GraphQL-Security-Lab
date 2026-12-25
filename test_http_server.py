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

    def test_unknown_route(self):
        status, _ = self.request(
            "{ health }", path="/unknown"
        )

        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main(verbosity=2)
