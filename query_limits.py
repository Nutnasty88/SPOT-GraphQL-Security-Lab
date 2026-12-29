from graphql import parse, GraphQLError
from graphql.language import FieldNode, OperationDefinitionNode


MAX_QUERY_BYTES = 4096
MAX_QUERY_TOKENS = 256
MAX_FIELDS = 32
MAX_DEPTH = 6
MAX_MUTATION_ROOT_FIELDS = 1


class MutationPreflightError(GraphQLError):
    """Mutation request rejected before execution."""


def prepare_document(query):
    if not isinstance(query, str) or not query.strip():
        raise GraphQLError("Invalid request")

    if len(query.encode("utf-8")) > MAX_QUERY_BYTES:
        raise GraphQLError("Query limit exceeded")

    document = parse(
        query,
        max_tokens=MAX_QUERY_TOKENS
    )

    if len(document.definitions) != 1:
        raise GraphQLError("Invalid request")

    operation = document.definitions[0]

    if not isinstance(operation, OperationDefinitionNode):
        raise GraphQLError("Invalid request")

    if (
        operation.operation.value == "mutation"
        and len(operation.selection_set.selections)
        > MAX_MUTATION_ROOT_FIELDS
    ):
        raise MutationPreflightError("Mutation field limit exceeded")

    stack = [
        (operation.selection_set, 1)
    ]

    field_count = 0

    while stack:
        selection_set, depth = stack.pop()

        if depth > MAX_DEPTH:
            raise GraphQLError("Query limit exceeded")

        for selection in selection_set.selections:
            if not isinstance(selection, FieldNode):
                raise GraphQLError("Unsupported selection")

            field_count += 1

            if field_count > MAX_FIELDS:
                raise GraphQLError("Query limit exceeded")

            if selection.selection_set is not None:
                stack.append(
                    (selection.selection_set, depth + 1)
                )

    return document
