import http.client
import json
import threading
import unittest
from unittest.mock import patch

from server import create_server


class RequestValidationTests(unittest.TestCase):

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

    def post(self, body, content_type="application/json"):
        headers = {}

        if content_type is not None:
            headers["Content-Type"] = content_type

        connection = http.client.HTTPConnection(
            "127.0.0.1",
            self.port,
            timeout=5
        )

        try:
            connection.request(
                "POST", "/graphql",
                body=body,
                headers=headers
            )

            response = connection.getresponse()
            return response.status, response.read()

        finally:
            connection.close()

    def test_valid_json_request(self):
        status, body = self.post(b'{"query":"{ health }"}')

        self.assertEqual(status, 200)
        self.assertEqual(
            json.loads(body)["data"]["health"], "ok"
        )

    def test_http_error_validation_sanitized(self):
        for query in ["{", "{ unknownField }"]:
            with self.subTest(query=query):
                status, body = self.post(
                    json.dumps({"query": query}).encode()
                )

                result = json.loads(body)
                error = result["errors"][0]

                self.assertEqual(status, 200)
                self.assertEqual(
                    error["message"], "Invalid request"
                )
                self.assertNotIn("unknownField", str(result))
                self.assertRegex(
                    error["extensions"]["reference"],
                    r"^[0-9a-f]{32}$"
                )

    def test_http_error_internal_sanitized(self):
        with patch.object(
            self.server.core,
            "read_record",
            side_effect=RuntimeError("SYNTHETIC_HTTP_SECRET")
        ):
            status, body = self.post(
                b'{"query":"{ record(recordId: \\"workout-1\\") { owner } }"}'
            )

        result = json.loads(body)

        self.assertEqual(status, 200)
        self.assertIsNone(result["data"]["record"])
        self.assertEqual(
            result["errors"][0]["message"],
            "Internal server error"
        )
        self.assertNotIn(
            "SYNTHETIC_HTTP_SECRET", str(result)
        )

    def test_http_error_access_denial(self):
        status, body = self.post(
            b'{"query":"{ me { username } }"}'
        )

        result = json.loads(body)

        self.assertEqual(status, 200)
        self.assertEqual(
            result["errors"][0]["message"],
            "Access denied"
        )
        self.assertIsNone(result["data"]["me"])

    def test_http_error_partial_data_preserved(self):
        status, body = self.post(
            b'{"query":"{ health me { username } }"}'
        )

        result = json.loads(body)

        self.assertEqual(status, 200)
        self.assertEqual(result["data"]["health"], "ok")
        self.assertIsNone(result["data"]["me"])
        self.assertEqual(
            result["errors"][0]["path"], ["me"]
        )

    def test_empty_body_rejected(self):
        status, _ = self.post(b"")
        self.assertEqual(status, 400)

    def test_invalid_json_rejected(self):
        status, _ = self.post(b'{"query":')
        self.assertEqual(status, 400)

    def test_non_object_json_rejected(self):
        status, _ = self.post(b"[]")
        self.assertEqual(status, 400)

    def test_missing_query_rejected(self):
        status, _ = self.post(b"{}")
        self.assertEqual(status, 400)

    def test_invalid_query_type_rejected(self):
        for value in [None, 123, "", "   "]:
            with self.subTest(value=value):
                status, _ = self.post(
                    json.dumps({"query": value}).encode()
                )

                self.assertEqual(status, 400)

    def test_unsupported_content_type_rejected(self):
        for content_type in ["text/plain", None]:
            with self.subTest(content_type=content_type):
                status, _ = self.post(
                    b'{"query":"{ health }"}',
                    content_type
                )

                self.assertEqual(status, 415)

    def test_invalid_utf8_rejected(self):
        status, _ = self.post(b"\xff")
        self.assertEqual(status, 400)

    def test_exact_body_limit_allowed(self):
        body = b'{"query":"{ health }"}'.ljust(4096, b" ")

        status, response = self.post(body)

        self.assertEqual(status, 200)
        self.assertEqual(
            json.loads(response)["data"]["health"], "ok"
        )

    def test_above_body_limit_rejected(self):
        body = b'{"query":"{ health }"}'.ljust(4097, b" ")

        status, _ = self.post(body)
        self.assertEqual(status, 413)


if __name__ == "__main__":
    unittest.main(verbosity=2)
