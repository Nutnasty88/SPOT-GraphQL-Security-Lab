from graphql import build_schema, graphql_sync
from safe_errors import format_error
import json

schema = build_schema("""
    type Query {
        health: String!
        demo: String
    }
""")

def resolve_demo(root, info):
    raise RuntimeError("SYNTHETIC_INTERNAL_SECRET")

schema.query_type.fields["demo"].resolve = resolve_demo

def sanitize_result(result):
    response = result.formatted

    if result.errors:
        response["errors"] = [
            format_error(
                error.original_error or error
            )
            for error in result.errors
        ]

    return response

result = graphql_sync(schema, "{ demo }")
response = sanitize_result(result)

serialized = json.dumps(response, indent=2)

assert "SYNTHETIC_INTERNAL_SECRET" not in serialized
assert response["errors"][0]["message"] == "Internal server error"
assert "reference" in response["errors"][0]

print(serialized)
print("\nPASS: GraphQL internal error sanitized")
