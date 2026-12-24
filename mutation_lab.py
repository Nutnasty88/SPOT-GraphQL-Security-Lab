from graphql import build_schema, graphql_sync, GraphQLError
from session_manager import SessionManager
from data_integrity import update_visibility
import json

manager = SessionManager()

records = {
    "workout-1": {
        "owner": "alice",
        "activity": "Running",
        "visibility": "public"
    }
}

schema = build_schema("""
    enum Visibility {
        PUBLIC
        FRIENDS
        PRIVATE
    }

    type Workout {
        activity: String!
        visibility: String!
    }

    type Query {
        health: String!
    }

    type Mutation {
        changeVisibility(
            id: ID!
            visibility: Visibility!
        ): Workout
    }
""")

def resolve_change(root, info, id, visibility):
    user = manager.validate(info.context.get("token"))

    if user is None or id not in records:
        raise GraphQLError("Access denied")

    try:
        updated = update_visibility(
            user, records[id], visibility.lower()
        )
    except (PermissionError, ValueError):
        raise GraphQLError("Access denied")

    records[id] = updated
    return updated

schema.mutation_type.fields[
    "changeVisibility"
].resolve = resolve_change

token = manager.create("alice")

result = graphql_sync(
    schema,
    '''
    mutation {
        changeVisibility(
            id: "workout-1"
            visibility: PRIVATE
        ) {
            activity
            visibility
        }
    }
    ''',
    context_value={"token": token}
)

assert not result.errors
assert records["workout-1"]["visibility"] == "private"
assert records["workout-1"]["owner"] == "alice"

print(json.dumps(result.formatted, indent=2))
print("\nPASS: Secure mutation completed")
