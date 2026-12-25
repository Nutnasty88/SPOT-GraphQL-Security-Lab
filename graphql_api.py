from graphql import (
    build_schema,
    execute_sync,
    validate,
    ExecutionResult,
    GraphQLError
)
from query_limits import prepare_document
from graphql_errors import SafeGraphQLError, sanitize_result
from safe_errors import format_error
from audit_log import record_event, record_error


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
        record_error("profile_access", error)
        raise SafeGraphQLError(error)

    record_event("profile_access", "allowed")
    return {"username": user}


def resolve_record(root, info, recordId):
    core = info.context["core"]
    token = info.context.get("token")

    result = core.read_record(token, recordId)

    if "error" in result:
        error = result["error"]
        record_error("record_read", error)

        raise SafeGraphQLError(error)

    record_event("record_read", "allowed")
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
        record_error("visibility_change", error)

        raise SafeGraphQLError(error)

    record_event("visibility_change", "allowed")
    return result["data"]


schema.mutation_type.fields[
    "changeVisibility"
].resolve = resolve_change_visibility

schema.query_type.fields["me"].resolve = resolve_me
schema.query_type.fields["record"].resolve = resolve_record


def execute_query(core, query, token=None):
    try:
        document = prepare_document(query)
    except (GraphQLError, RecursionError, UnicodeError):
        return sanitize_result(
            ExecutionResult(
                errors=[GraphQLError("Invalid request")]
            )
        )

    errors = validate(schema, document)

    if errors:
        return sanitize_result(
            ExecutionResult(errors=errors)
        )

    result = execute_sync(
        schema,
        document,
        root_value={
            "health": "ok",
            "service": "SPOT GraphQL Lab"
        },
        context_value={
            "core": core,
            "token": token
        }
    )
    return sanitize_result(result)
