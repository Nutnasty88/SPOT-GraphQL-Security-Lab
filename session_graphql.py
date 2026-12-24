from graphql import build_schema, graphql_sync, GraphQLError
from session_manager import SessionManager
import json

manager = SessionManager()

schema = build_schema("""
    type Profile {
        username: String!
    }

    type Query {
        me: Profile
    }
""")

def resolve_me(root, info):
    token = info.context.get("token")
    user = manager.validate(token)

    if user is None:
        raise GraphQLError("Authentication required")

    return {"username": user}

schema.query_type.fields["me"].resolve = resolve_me

def query_profile(token):
    return graphql_sync(
        schema,
        "{ me { username } }",
        context_value={"token": token}
    ).formatted

token = manager.create("alice")

print("\nVALID SESSION:")
result = query_profile(token)
assert result["data"]["me"]["username"] == "alice"
print(json.dumps(result, indent=2))

manager.revoke(token)

print("\nREVOKED SESSION:")
result = query_profile(token)
assert result["data"]["me"] is None
assert "errors" in result
print(json.dumps(result, indent=2))

print("\nANONYMOUS SESSION:")
result = query_profile(None)
assert result["data"]["me"] is None
assert "errors" in result
print(json.dumps(result, indent=2))

print("\n3/3 GraphQL session checks passed")
