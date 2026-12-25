from graphql import build_schema, graphql_sync, GraphQLError
from safe_errors import format_error


schema = build_schema("""
    type Profile {
        username: String!
    }

    type WorkoutRecord {
        owner: String!
        activity: String!
        visibility: String!
    }

    enum Visibility {
        PUBLIC
        FRIENDS
        PRIVATE
    }

    type Mutation {
        changeVisibility(
            recordId: ID!
            visibility: Visibility!
        ): WorkoutRecord
    }

    type Query {
        health: String!
        service: String!
        me: Profile
        record(recordId: ID!): WorkoutRecord
    }
""")


def resolve_me(root, info):
    core = info.context["core"]
    token = info.context.get("token")
    user = core.sessions.validate(token)

    if user is None:
        error = format_error(PermissionError())
        raise GraphQLError(
            error["message"],
            extensions={"reference": error["reference"]}
        )

    return {"username": user}


def resolve_record(root, info, recordId):
    core = info.context["core"]
    token = info.context.get("token")

    result = core.read_record(token, recordId)

    if "error" in result:
        error = result["error"]

        raise GraphQLError(
            error["message"],
            extensions={"reference": error["reference"]}
        )

    return result["data"]


def resolve_change_visibility(
    root, info, recordId, visibility
):
    core = info.context["core"]
    token = info.context.get("token")

    result = core.change_visibility(
        token,
        recordId,
        visibility.lower()
    )

    if "error" in result:
        error = result["error"]

        raise GraphQLError(
            error["message"],
            extensions={"reference": error["reference"]}
        )

    return result["data"]


schema.mutation_type.fields[
    "changeVisibility"
].resolve = resolve_change_visibility

schema.query_type.fields["me"].resolve = resolve_me
schema.query_type.fields["record"].resolve = resolve_record


def execute_query(core, query, token=None):
    return graphql_sync(
        schema,
        query,
        root_value={
            "health": "ok",
            "service": "SPOT GraphQL Lab"
        },
        context_value={
            "core": core,
            "token": token
        }
    ).formatted
