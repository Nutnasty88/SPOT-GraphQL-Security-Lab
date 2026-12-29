from graphql import build_schema, graphql_sync, GraphQLError
from safe_errors import format_error
from execution_budget import ResolverBudgetExceeded
import json


class SafeGraphQLError(GraphQLError):

    def __init__(self, safe_error):
        super().__init__(
            safe_error["message"],
            extensions={
                "reference": safe_error["reference"]
            }
        )


def sanitize_result(result):
    response = result.formatted

    if not result.errors:
        return response

    sanitized = []

    for error in result.errors:
        original = error.original_error

        if isinstance(error, SafeGraphQLError):
            trusted = error
        elif isinstance(original, SafeGraphQLError):
            trusted = original
        else:
            trusted = None

        if trusted is not None:
            safe = {
                "message": trusted.message,
                "extensions": {
                    "reference": trusted.extensions["reference"]
                }
            }
        else:
            if (
                error.path is None
                or isinstance(original, ResolverBudgetExceeded)
            ):
                details = format_error(ValueError())
            else:
                details = format_error(original or error)

            safe = {
                "message": details["message"],
                "extensions": {
                    "reference": details["reference"]
                }
            }

        if error.path is not None:
            safe["path"] = error.path

        sanitized.append(safe)

    response["errors"] = sanitized
    return response


def main():
    schema = build_schema("""
        type Query {
            demo: String
        }
    """)

    def resolve_demo(root, info):
        raise RuntimeError("SYNTHETIC_INTERNAL_SECRET")

    schema.query_type.fields["demo"].resolve = resolve_demo

    response = sanitize_result(
        graphql_sync(schema, "{ demo }")
    )

    serialized = json.dumps(response, indent=2)

    assert "SYNTHETIC_INTERNAL_SECRET" not in serialized
    assert response["errors"][0]["message"] == "Internal server error"
    assert "reference" in response["errors"][0]["extensions"]

    print(serialized)
    print("PASS: GraphQL internal error sanitized")


if __name__ == "__main__":
    main()
