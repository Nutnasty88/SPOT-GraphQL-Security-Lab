import pytest

from role_policy import Role
from security_core import SecurityCore
from record_repository import InMemoryRecordRepository


PRINCIPALS = [
    (None, None, {"public"}, False),
    ("alice", Role.GUEST, {"public"}, False),
    ("alice", Role.AUDITOR, {"public"}, False),
    ("alice", Role.MEMBER,
     {"public", "friends", "private"}, True),
    ("bob", Role.MEMBER,
     {"public", "friends"}, False),
    ("charlie", Role.MEMBER, {"public"}, False),
]


def make_core(visibility):
    return SecurityCore(
        repository=InMemoryRecordRepository({
            "workout-1": {
                "owner": "alice",
                "activity": "Running",
                "visibility": visibility
            }
        })
    )


@pytest.mark.parametrize(
    "username,role,allowed,can_update", PRINCIPALS
)
@pytest.mark.parametrize(
    "visibility", ["public", "friends", "private"]
)
def test_read_matrix(
    username, role, allowed, can_update, visibility
):
    core = make_core(visibility)

    token = (
        None if username is None
        else core.sessions.create(username, role=role)
    )

    result = core.read_record(token, "workout-1")

    if visibility in allowed:
        assert "data" in result
    else:
        assert "data" not in result
        assert result["error"]["message"] == "Access denied"


@pytest.mark.parametrize(
    "username,role,allowed,can_update", PRINCIPALS
)
def test_update_matrix(
    username, role, allowed, can_update
):
    core = make_core("private")

    token = (
        None if username is None
        else core.sessions.create(username, role=role)
    )

    before = core.repository.get("workout-1")
    result = core.change_visibility(
        token, "workout-1", "public"
    )

    if can_update:
        assert result["data"]["visibility"] == "public"
    else:
        assert result["error"]["message"] == "Access denied"
        assert core.repository.get("workout-1") == before


def test_invalid_session_denied():
    core = make_core("public")
    result = core.read_record("invalid", "workout-1")
    assert "data" not in result


def test_revoked_session_denied():
    core = make_core("public")
    token = core.sessions.create("alice")
    core.sessions.revoke(token)
    result = core.read_record(token, "workout-1")
    assert "data" not in result
