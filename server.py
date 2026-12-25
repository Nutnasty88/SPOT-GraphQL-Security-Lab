from http.server import BaseHTTPRequestHandler, HTTPServer
from graphql_api import execute_query
from security_core import SecurityCore
import json


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/graphql":
            self.send_error(404)
            return

        try:
            length = int(self.headers.get("Content-Length", 0))

            if not 0 < length <= 4096:
                self.send_error(400)
                return

            payload = json.loads(self.rfile.read(length))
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
                    self.send_error(400, "Invalid request")
                    return

                token = parts[1]

            result = execute_query(
                self.server.core,
                payload["query"],
                token
            )

            body = json.dumps(result).encode()

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        except (ValueError, KeyError, TypeError):
            self.send_error(400, "Invalid request")

def create_server(port=8766, core=None):
    server = HTTPServer(("127.0.0.1", port), Handler)
    server.core = SecurityCore() if core is None else core
    return server


def main():
    with create_server() as server:
        print("SPOT GraphQL Lab: http://127.0.0.1:8766/graphql")
        server.serve_forever()


if __name__ == "__main__":
    main()
