import http.client
import json
import threading
import unittest

from server import create_server


class HTTPResponseTests(unittest.TestCase):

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

    def post(
        self,
        body=b'{"query":"{ health }"}',
        path="/graphql",
        content_type="application/json"
    ):
        connection = http.client.HTTPConnection(
            "127.0.0.1",
            self.port,
            timeout=5
        )

        try:
            connection.request(
                "POST", path,
                body=body,
                headers={"Content-Type": content_type}
            )

            response = connection.getresponse()
            headers = {
                key.lower(): value
                for key, value in response.getheaders()
            }
            raw = response.read()

            self.assertEqual(
                int(headers["content-length"]), len(raw)
            )

            return response.status, headers, json.loads(raw)

        finally:
            connection.close()

    def assert_error(self, response, status, message):
        actual, headers, payload = response

        self.assertEqual(actual, status)
        self.assertEqual(
            headers["content-type"], "application/json"
        )
        self.assertEqual(
            headers["cache-control"], "no-store"
        )

        error = payload["errors"][0]

        self.assertEqual(error["message"], message)
        self.assertRegex(
            error["extensions"]["reference"],
            r"^[0-9a-f]{32}$"
        )

    def test_success_json_response(self):
        status, headers, payload = self.post()

        self.assertEqual(status, 200)
        self.assertEqual(
            headers["content-type"], "application/json"
        )
        self.assertEqual(payload["data"]["health"], "ok")

    def test_success_cache_disabled(self):
        _, headers, _ = self.post()
        self.assertEqual(headers["cache-control"], "no-store")

    def test_bad_request_json(self):
        self.assert_error(
            self.post(body=b"{}"),
            400,
            "Invalid request"
        )

    def test_not_found_json(self):
        self.assert_error(
            self.post(path="/unknown"),
            404,
            "Not found"
        )

    def test_body_limit_json(self):
        body = b'{"query":"{ health }"}'.ljust(4097, b" ")

        self.assert_error(
            self.post(body=body),
            413,
            "Request too large"
        )

    def test_unsupported_media_json(self):
        self.assert_error(
            self.post(content_type="text/plain"),
            415,
            "Unsupported media type"
        )

    def test_error_reference_unique(self):
        _, _, first = self.post(body=b"{}")
        _, _, second = self.post(body=b"{}")

        self.assertNotEqual(
            first["errors"][0]["extensions"]["reference"],
            second["errors"][0]["extensions"]["reference"]
        )

    def test_error_connection_closed(self):
        status, headers, _ = self.post(body=b"{}")

        self.assertEqual(status, 400)
        self.assertEqual(headers["connection"], "close")


if __name__ == "__main__":
    unittest.main(verbosity=2)
