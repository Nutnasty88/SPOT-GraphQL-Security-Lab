from http.server import BaseHTTPRequestHandler, HTTPServer
from graphql_api import execute_query
from security_core import SecurityCore
from sqlite_repository import SQLiteRecordRepository
from safe_errors import format_error
import json
import math
import logging
import argparse
import io
import time
from request_deadline import DeadlineSocketReader
from execution_budget import (
    MAX_RESOLVER_CALLS,
    validate_query_budget_limit
)

DEFAULT_CONNECTION_TIMEOUT = 5.0
DEFAULT_REQUEST_DEADLINE = 10.0


class Handler(BaseHTTPRequestHandler):

    def setup(self):
        self.timeout = self.server.connection_timeout
        deadline = (
            time.monotonic() + self.server.request_deadline
        )

        super().setup()

        original_reader = self.rfile

        self.rfile = io.BufferedReader(
            DeadlineSocketReader(
                self.connection,
                deadline=deadline,
                inactivity_timeout=self.timeout
            )
        )

        original_reader.close()

    def send_json_response(self, status, payload, close=False):
        body = json.dumps(payload).encode("utf-8")

        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")

        if close:
            self.close_connection = True
            self.send_header("Connection", "close")

        self.end_headers()
        self.wfile.write(body)

    def send_api_error(self, status):
        messages = {
            400: "Invalid request",
            404: "Not found",
            413: "Request too large",
            415: "Unsupported media type"
        }

        details = format_error(ValueError())

        self.send_json_response(
            status,
            {
                "errors": [
                    {
                        "message": messages.get(
                            status, "Invalid request"
                        ),
                        "extensions": {
                            "reference": details["reference"]
                        }
                    }
                ]
            },
            close=True
        )

    def do_POST(self):
        if self.path != "/graphql":
            self.send_api_error(404)
            return

        try:
            lengths = self.headers.get_all(
                "Content-Length", []
            )

            if (
                len(lengths) != 1
                or self.headers.get_all("Transfer-Encoding", [])
            ):
                self.send_api_error(400)
                return

            length_value = lengths[0].strip()

            if not (
                length_value.isascii()
                and length_value.isdigit()
            ):
                self.send_api_error(400)
                return

            length = int(length_value)

            if length <= 0:
                self.send_api_error(400)
                return

            if length > 4096:
                self.send_api_error(413)
                return

            content_types = self.headers.get_all(
                "Content-Type", []
            )

            if (
                len(content_types) != 1
                or self.headers.get_content_type()
                != "application/json"
            ):
                self.send_api_error(415)
                return

            raw = self.rfile.read(length)

            if len(raw) != length:
                self.send_api_error(400)
                return

            payload = json.loads(raw.decode("utf-8"))

            if not isinstance(payload, dict):
                self.send_api_error(400)
                return

            query = payload.get("query")

            if not isinstance(query, str) or not query.strip():
                self.send_api_error(400)
                return
            headers = self.headers.get_all(
                "Authorization", []
            )

            token = None

            if headers:
                parts = headers[0].split()

                if (
                    len(headers) != 1
                    or len(parts) != 2
                    or parts[0].lower() != "bearer"
                ):
                    self.send_api_error(400)
                    return

                token = parts[1]

            result = execute_query(
                self.server.core,
                query,
                token,
                max_resolver_calls=self.server.max_resolver_calls
            )

            self.send_json_response(200, result)

        except (ValueError, KeyError, TypeError):
            self.send_api_error(400)

def create_server(
    port=8766,
    core=None,
    connection_timeout=DEFAULT_CONNECTION_TIMEOUT,
    database_path=None,
    request_deadline=DEFAULT_REQUEST_DEADLINE,
    max_resolver_calls=MAX_RESOLVER_CALLS
):
    if (
        isinstance(connection_timeout, bool)
        or not isinstance(connection_timeout, (int, float))
        or not math.isfinite(connection_timeout)
        or connection_timeout <= 0
    ):
        raise ValueError("Invalid connection timeout")
    if (
        isinstance(request_deadline, bool)
        or not isinstance(request_deadline, (int, float))
        or not math.isfinite(request_deadline)
        or request_deadline <= 0
    ):
        raise ValueError("Invalid request deadline")

    validate_query_budget_limit(max_resolver_calls)

    if core is not None and database_path is not None:
        raise ValueError(
            "Specify either core or database_path, not both"
        )

    server = HTTPServer(("127.0.0.1", port), Handler)

    try:
        if database_path is not None:
            core = SecurityCore(
                repository=SQLiteRecordRepository(database_path)
            )

        server.connection_timeout = connection_timeout
        server.request_deadline = request_deadline
        server.max_resolver_calls = max_resolver_calls
        server.core = SecurityCore() if core is None else core
        return server

    except BaseException:
        server.server_close()
        raise


def main(argv=None):
    logging.basicConfig(
        level=logging.INFO,
        format="%(message)s"
    )
    parser = argparse.ArgumentParser(
        description="SPOT GraphQL Security Lab"
    )

    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument(
        "--database", default=None,
        help="Optional path to a SQLite database"
    )

    parser.add_argument(
        "--connection-timeout",
        type=float,
        default=DEFAULT_CONNECTION_TIMEOUT,
        help="Socket inactivity timeout in seconds"
    )

    parser.add_argument(
        "--request-deadline",
        type=float,
        default=DEFAULT_REQUEST_DEADLINE,
        help="Absolute request reception deadline in seconds"
    )

    parser.add_argument(
        '--max-resolver-calls',
        type=int,
        default=MAX_RESOLVER_CALLS,
        help='Maximum resolver calls per query (1-32)'
    )

    args = parser.parse_args(argv)

    try:
        validate_query_budget_limit(args.max_resolver_calls)
    except ValueError as error:
        parser.error(str(error))

    for value in (
        args.connection_timeout,
        args.request_deadline
    ):
        if not math.isfinite(value) or value <= 0:
            parser.error("Timeouts must be positive finite numbers")


    with create_server(
        port=args.port,
        database_path=args.database,
        connection_timeout=args.connection_timeout,
        request_deadline=args.request_deadline,
        max_resolver_calls=args.max_resolver_calls
    ) as server:
        print(
            f"SPOT GraphQL Lab: "
            f"http://127.0.0.1:{server.server_address[1]}/graphql",
            flush=True
        )

        print(
            "Storage mode: SQLite"
            if args.database is not None
            else "Storage mode: in-memory",
            flush=True
        )

        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
