"""Regression tests for UTF-8 query byte limits."""

import pytest
from graphql import GraphQLError
from query_limits import prepare_document


def test_unicode_exact_byte_limit(monkeypatch):
    query = "{ health } # café"
    byte_count = len(query.encode("utf-8"))

    monkeypatch.setattr(
        "query_limits.MAX_QUERY_BYTES", byte_count
    )

    document = prepare_document(query)
    assert len(document.definitions) == 1


def test_unicode_above_byte_limit(monkeypatch):
    query = "{ health } # café"
    byte_count = len(query.encode("utf-8"))

    monkeypatch.setattr(
        "query_limits.MAX_QUERY_BYTES", byte_count - 1
    )

    with pytest.raises(GraphQLError, match="Query limit exceeded"):
        prepare_document(query)
