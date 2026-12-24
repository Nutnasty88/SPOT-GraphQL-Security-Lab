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

result = graphql_sync(
    schema,
    "{ health service }",
    root_value=root
)

print(json.dumps(result.formatted, indent=2))
