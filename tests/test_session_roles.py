import pytest

from session_manager import SessionManager
from role_policy import Role


def test_default_member_role():
    manager = SessionManager()
    token = manager.create("alice")

    assert manager.resolve_session(token) == (
        "alice", Role.MEMBER
    )


@pytest.mark.parametrize("role", list(Role))
def test_explicit_role(role):
    manager = SessionManager()
    token = manager.create("alice", role=role)

    assert manager.resolve_session(token) == (
        "alice", role
    )


@pytest.mark.parametrize("role", [
    None, "", "admin", "member", 123, [], {}
])
def test_invalid_role_rejected(role):
    manager = SessionManager()

    with pytest.raises(ValueError):
        manager.create("alice", role=role)

    assert manager.sessions == {}


def test_role_isolation():
    manager = SessionManager()

    alice = manager.create("alice", role=Role.MEMBER)
    bob = manager.create("bob", role=Role.AUDITOR)

    assert manager.resolve_session(alice) == (
        "alice", Role.MEMBER
    )

    assert manager.resolve_session(bob) == (
        "bob", Role.AUDITOR
    )


def test_revoked_role_unavailable():
    manager = SessionManager()
    token = manager.create("alice", role=Role.AUDITOR)

    manager.revoke(token)

    assert manager.resolve_session(token) is None


def test_expired_role_unavailable():
    now = [1000]
    manager = SessionManager(
        ttl=60,
        clock=lambda: now[0]
    )

    token = manager.create("alice", role=Role.AUDITOR)

    now[0] += 60

    assert manager.resolve_session(token) is None


def test_backward_compatible_validation():
    manager = SessionManager()
    token = manager.create("alice", role=Role.AUDITOR)

    assert manager.validate(token) == "alice"


def test_unknown_session_denied():
    manager = SessionManager()

    assert manager.resolve_session("invalid") is None
    assert manager.resolve_session(None) is None
