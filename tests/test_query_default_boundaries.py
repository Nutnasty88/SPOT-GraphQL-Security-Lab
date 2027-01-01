import pytest
from graphql import GraphQLError

from query_limits import prepare_document, MAX_FIELDS


def test_default_field_limit_allowed():
    query = "{ " + " ".join(
        ["health"] * MAX_FIELDS
    ) + " }"

    document = prepare_document(query)
    assert len(document.definitions) == 1


def test_default_field_limit_exceeded():
    query = "{ " + " ".join(
        ["health"] * (MAX_FIELDS + 1)
    ) + " }"

    with pytest.raises(
        GraphQLError, match="Query limit exceeded"
    ):
        prepare_document(query)


def test_default_depth_limit_allowed():
    from query_limits import MAX_DEPTH

    query = "{ node " * (MAX_DEPTH - 1)
    query += "{ health }"
    query += " }" * (MAX_DEPTH - 1)

    document = prepare_document(query)
    assert len(document.definitions) == 1


def test_default_depth_limit_exceeded():
    from query_limits import MAX_DEPTH

    query = "{ node " * MAX_DEPTH
    query += "{ health }"
    query += " }" * MAX_DEPTH

    with pytest.raises(
        GraphQLError, match="Query limit exceeded"
    ):
        prepare_document(query)


@pytest.mark.parametrize("extra", [0, 1])
def test_default_token_boundary(extra):
    from graphql import parse
    from query_limits import MAX_QUERY_TOKENS

    query = "{ " + " ".join(
        ["health"] * (MAX_QUERY_TOKENS - 2 + extra)
    ) + " }"

    if extra:
        with pytest.raises(GraphQLError):
            parse(query, max_tokens=MAX_QUERY_TOKENS)
    else:
        document = parse(
            query, max_tokens=MAX_QUERY_TOKENS
        )
        assert len(document.definitions) == 1
