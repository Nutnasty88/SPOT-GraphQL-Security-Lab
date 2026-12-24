from graphql import build_schema, graphql_sync, GraphQLError
import json

schema = build_schema("""
    type Profile {
        name: String!
        privacy: String!
    }

    type Query {
        me: Profile
    }
""")

profiles = {
    "alice": {"name": "Alice", "privacy": "private"},
    "bob": {"name": "Bob", "privacy": "private"}
}

def resolve_me(root, info):
    user = info.context.get("user")

    if user not in profiles:
        raise GraphQLError("Authentication required")

    return profiles[user]

schema.query_type.fields["me"].resolve = resolve_me

for user in ["alice", "bob", None]:
    print(f"\nIdentity: {user}")

    result = graphql_sync(
        schema,
        "{ me { name privacy } }",
        context_value={"user": user}
    )

    print(json.dumps(result.formatted, indent=2))
