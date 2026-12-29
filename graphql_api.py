from graphql import (
    build_schema,
    execute_sync,
    validate,
    ExecutionResult,
    GraphQLError
)
from query_limits import (
    prepare_document,
    MutationPreflightError
)
from execution_budget import (
    ResolverBudget,
    ResolverBudgetMiddleware,
    MAX_RESOLVER_CALLS,
    validate_query_budget_limit
)
from graphql_errors import SafeGraphQLError, sanitize_result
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
    result = core.read_profile(token)

    if "error" in result:
        error = result["error"]
        record_error("profile_access", error)
        raise SafeGraphQLError(error)

    record_event("profile_access", "allowed")
    return result["data"]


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


def execute_query(
    core, query, token=None, *, max_resolver_calls=None
):
    limit = validate_query_budget_limit(
        MAX_RESOLVER_CALLS if max_resolver_calls is None
        else max_resolver_calls
    )
    try:
        document = prepare_document(query)
    except MutationPreflightError as error:
        response = sanitize_result(
            ExecutionResult(errors=[error])
        )

        record_event(
            "mutation_preflight",
            "rejected",
            reference=response["errors"][0]["extensions"]["reference"]
        )

        return response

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

    operation = document.definitions[0]
    middleware = None

    if operation.operation.value == "query":
        budget = ResolverBudget(limit)
        middleware = [ResolverBudgetMiddleware(budget)]

    result = execute_sync(
        schema,
        document,
        root_value={
            "health": "ok",
            "service": "SPOT GraphQL Lab"
        },
        middleware=middleware,
        context_value={
            "core": core,
            "token": token
        }
    )
    return sanitize_result(result)
