import pytest

from security_core import SecurityCore
from session_manager import SessionManager
from role_policy import Role


def test_rotated_token_preserves_core_authorization():
    core = SecurityCore()

    original = core.sessions.create("alice")
    rotated = core.sessions.rotate(original)

    assert "error" in core.read_profile(original)
    assert core.read_profile(rotated) == {
        "data": {"username": "alice"}
    }


def test_rotation_preserves_guest_restrictions():
    core = SecurityCore()

    original = core.sessions.create(
        "alice", role=Role.GUEST
    )

    rotated = core.sessions.rotate(original)

    assert "error" in core.read_profile(rotated)


def test_account_revocation_denies_core_access():
    core = SecurityCore()

    alice_one = core.sessions.create("alice")
    alice_two = core.sessions.create("alice")
    bob = core.sessions.create("bob")

    assert core.sessions.revoke_all("alice") == 2

    assert "error" in core.read_profile(alice_one)
    assert "error" in core.read_profile(alice_two)

    assert core.read_profile(bob) == {
        "data": {"username": "bob"}
    }


def test_expired_rotated_session_denied_by_core():
    now = [1000]

    core = SecurityCore()
    core.sessions = SessionManager(
        ttl=60,
        clock=lambda: now[0]
    )

    original = core.sessions.create("alice")

    now[0] += 30
    rotated = core.sessions.rotate(original)

    assert "data" in core.read_profile(rotated)

    now[0] += 30

    assert "error" in core.read_profile(rotated)
    assert core.sessions.list_active("alice") == []


def test_complete_session_lifecycle():
    now = [1000]

    core = SecurityCore()
    core.sessions = SessionManager(
        ttl=60,
        clock=lambda: now[0],
        max_sessions_per_user=2
    )

    original = core.sessions.create("alice")
    second = core.sessions.create("alice")
    bob = core.sessions.create("bob")

    with pytest.raises(ValueError):
        core.sessions.create("alice")

    rotated = core.sessions.rotate(original)

    assert "error" in core.read_profile(original)
    assert "data" in core.read_profile(rotated)
    assert len(core.sessions.list_active("alice")) == 2

    assert core.sessions.revoke_all("alice") == 2

    assert "error" in core.read_profile(rotated)
    assert "error" in core.read_profile(second)
    assert "data" in core.read_profile(bob)

    replacement = core.sessions.create("alice")

    assert "data" in core.read_profile(replacement)

    now[0] += 60

    assert core.sessions.purge_expired() == 2
    assert "error" in core.read_profile(replacement)
    assert "error" in core.read_profile(bob)
