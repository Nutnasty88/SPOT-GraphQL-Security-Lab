from http.server import BaseHTTPRequestHandler, HTTPServer
from graphql import build_schema, graphql_sync
import json

schema = build_schema("""
    type Query {
        health: String!
        service: String!
    }
""")

root = {
    "health": "ok",
    "service": "SPOT GraphQL Lab"
}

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
            result = graphql_sync(
                schema,
                payload["query"],
                root_value=root
            )

            body = json.dumps(result.formatted).encode()

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        except (ValueError, KeyError, TypeError):
            self.send_error(400, "Invalid request")

print("SPOT GraphQL Lab: http://127.0.0.1:8766/graphql")
HTTPServer(("127.0.0.1", 8766), Handler).serve_forever()
