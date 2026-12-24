from graphql import build_schema, graphql_sync
from access_policy import can_view
import json

schema = build_schema("""
    type Workout {
        activity: String!
        visibility: String!
    }

    type Query {
        workouts: [Workout!]!
    }
""")

workouts = [
    {
        "owner": "alice",
        "activity": "Running",
        "visibility": "public"
    },
    {
        "owner": "alice",
        "activity": "Cycling",
        "visibility": "friends"
    },
    {
        "owner": "alice",
        "activity": "Strength training",
        "visibility": "private"
    }
]

def resolve_workouts(root, info):
    viewer = info.context.get("user")

    return [
        workout for workout in workouts
        if can_view(
            viewer,
            workout["owner"],
            workout["visibility"],
            ["bob"]
        )
    ]

schema.query_type.fields["workouts"].resolve = resolve_workouts

for viewer in ["alice", "bob", "charlie", None]:
    result = graphql_sync(
        schema,
        "{ workouts { activity visibility } }",
        context_value={"user": viewer}
    )

    print(f"\nViewer: {viewer}")
    print(json.dumps(result.formatted, indent=2))
