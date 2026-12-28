import pytest

from graphql_api import execute_query
from role_policy import Role
from security_core import SecurityCore


PROFILE_QUERY = "{ me { username } }"


@pytest.mark.parametrize("role,allowed", [
    (Role.GUEST, False),
    (Role.MEMBER, True),
    (Role.AUDITOR, True),
])
def test_profile_role_matrix(role, allowed):
    core = SecurityCore()
    token = core.sessions.create("alice", role=role)

    result = execute_query(core, PROFILE_QUERY, token)

    if allowed:
        assert result["data"]["me"]["username"] == "alice"
        assert "errors" not in result
    else:
        assert result["data"]["me"] is None
        assert result["errors"][0]["message"] == "Access denied"


def test_anonymous_profile_denied():
    core = SecurityCore()
    result = execute_query(core, PROFILE_QUERY)

    assert result["data"]["me"] is None
    assert result["errors"][0]["message"] == "Access denied"


@pytest.mark.parametrize("role", [
    Role.MEMBER, Role.AUDITOR
])
def test_revoked_profile_denied(role):
    core = SecurityCore()
    token = core.sessions.create("alice", role=role)
    core.sessions.revoke(token)

    result = execute_query(core, PROFILE_QUERY, token)

    assert result["data"]["me"] is None
    assert result["errors"][0]["message"] == "Access denied"


@pytest.mark.parametrize("role", [
    Role.MEMBER, Role.AUDITOR
])
def test_expired_profile_denied(role):
    core = SecurityCore()

    now = [1000]
    core.sessions.clock = lambda: now[0]

    token = core.sessions.create("alice", role=role)
    now[0] += core.sessions.ttl

    result = execute_query(core, PROFILE_QUERY, token)

    assert result["data"]["me"] is None
    assert result["errors"][0]["message"] == "Access denied"


@pytest.mark.parametrize("role", list(Role))
def test_public_service_available(role):
    core = SecurityCore()
    token = core.sessions.create("alice", role=role)

    result = execute_query(
        core, "{ health service }", token
    )

    assert result["data"]["health"] == "ok"
    assert result["data"]["service"] == "SPOT GraphQL Lab"
    assert "errors" not in result
