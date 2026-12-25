from graphql import build_schema, graphql_sync, GraphQLError
from safe_errors import format_error


schema = build_schema("""
    type Profile {
        username: String!
    }

    type Query {
        health: String!
        service: String!
        me: Profile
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


schema.query_type.fields["me"].resolve = resolve_me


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
