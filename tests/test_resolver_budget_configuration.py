import io
import json
import threading
import unittest

from contextlib import redirect_stdout, redirect_stderr
from http.client import HTTPConnection
from unittest.mock import patch

from execution_budget import (
    MAX_RESOLVER_CALLS,
    validate_query_budget_limit
)
from graphql_api import execute_query
from security_core import SecurityCore
from server import create_server, main


class ResolverBudgetConfigurationTests(unittest.TestCase):

    def test_valid_budget_boundaries(self):
        for value in (1, 16, 32):
            with self.subTest(value=value):
                self.assertEqual(
                    validate_query_budget_limit(value),
                    value
                )

    def test_invalid_budget_values(self):
        for value in (
            0, -1, 33, 1000, True, False,
            1.5, 2.0, "2", None
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    validate_query_budget_limit(value)

    def test_server_default_budget(self):
        with create_server(port=0) as server:
            self.assertEqual(
                server.max_resolver_calls,
                MAX_RESOLVER_CALLS
            )

    def test_server_custom_budget(self):
        with create_server(
            port=0, max_resolver_calls=5
        ) as server:
            self.assertEqual(server.max_resolver_calls, 5)

    def test_server_rejects_invalid_budget(self):
        for value in (0, -1, 33, True, 1.5, "2", None):
            with self.subTest(value=value):
                with patch("server.HTTPServer") as factory:
                    with self.assertRaises(ValueError):
                        create_server(
                            port=0,
                            max_resolver_calls=value
                        )

                    factory.assert_not_called()

    def test_cli_custom_budget_propagation(self):
        with patch("server.logging.basicConfig"):
            with patch("server.create_server") as factory:
                instance = (
                    factory.return_value.__enter__.return_value
                )
                instance.server_address = ("127.0.0.1", 8766)
                instance.serve_forever.side_effect = KeyboardInterrupt

                with redirect_stdout(io.StringIO()):
                    main(["--max-resolver-calls", "5"])

                self.assertEqual(
                    factory.call_args.kwargs["max_resolver_calls"],
                    5
                )

    def test_cli_rejects_invalid_budgets(self):
        for value in ("0", "-1", "33", "1.5", "invalid"):
            with self.subTest(value=value):
                with patch("server.create_server") as factory:
                    with redirect_stderr(io.StringIO()):
                        with self.assertRaises(SystemExit) as result:
                            main(["--max-resolver-calls", value])

                    self.assertEqual(result.exception.code, 2)
                    factory.assert_not_called()

    def test_explicit_query_budget_enforced(self):
        core = SecurityCore()

        result = execute_query(
            core,
            "{ health service }",
            max_resolver_calls=1
        )

        self.assertIn("errors", result)
        self.assertEqual(
            result["errors"][0]["message"],
            "Invalid request"
        )

    def test_exact_explicit_query_budget_allowed(self):
        result = execute_query(
            SecurityCore(),
            "{ health service }",
            max_resolver_calls=2
        )

        self.assertNotIn("errors", result)
        self.assertEqual(result["data"]["health"], "ok")

    def test_explicit_invalid_query_budget_rejected(self):
        for value in (0, -1, 33, True, 1.5, "2"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    execute_query(
                        SecurityCore(),
                        "{ health }",
                        max_resolver_calls=value
                    )

    def test_http_budget_enforcement_and_reset(self):
        with create_server(
            port=0, max_resolver_calls=1
        ) as server:

            worker = threading.Thread(
                target=server.serve_forever,
                daemon=True
            )
            worker.start()

            def request(query):
                connection = HTTPConnection(
                    "127.0.0.1",
                    server.server_address[1],
                    timeout=5
                )

                try:
                    connection.request(
                        "POST",
                        "/graphql",
                        body=json.dumps({"query": query}),
                        headers={
                            "Content-Type": "application/json"
                        }
                    )

                    response = connection.getresponse()
                    self.assertEqual(response.status, 200)

                    return json.loads(response.read())
                finally:
                    connection.close()

            try:
                exhausted = request("{ health service }")

                self.assertIn("errors", exhausted)
                self.assertEqual(
                    exhausted["errors"][0]["message"],
                    "Invalid request"
                )

                for _ in range(3):
                    result = request("{ health }")

                    self.assertNotIn("errors", result)
                    self.assertEqual(
                        result["data"]["health"],
                        "ok"
                    )

            finally:
                server.shutdown()
                worker.join(timeout=5)

            self.assertFalse(worker.is_alive())


if __name__ == "__main__":
    unittest.main(verbosity=2)
