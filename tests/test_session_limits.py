from concurrent.futures import ThreadPoolExecutor

import pytest

from session_manager import SessionManager
from role_policy import Role


def test_default_limit_is_unrestricted():
    manager = SessionManager()

    for _ in range(20):
        manager.create("alice")

    assert len(manager.list_active("alice")) == 20


def test_configured_limit_enforced():
    manager = SessionManager(max_sessions_per_user=2)

    manager.create("alice")
    manager.create("alice")

    with pytest.raises(ValueError, match="Active session limit reached"):
        manager.create("alice")

    assert len(manager.list_active("alice")) == 2


def test_limit_preserves_existing_sessions():
    manager = SessionManager(max_sessions_per_user=1)
    token = manager.create("alice")

    with pytest.raises(ValueError):
        manager.create("alice")

    assert manager.validate(token) == "alice"


def test_limit_isolated_by_account():
    manager = SessionManager(max_sessions_per_user=1)

    alice = manager.create("alice")
    bob = manager.create("bob")

    assert manager.validate(alice) == "alice"
    assert manager.validate(bob) == "bob"


def test_expired_session_releases_capacity():
    now = [1000]

    manager = SessionManager(
        ttl=60,
        clock=lambda: now[0],
        max_sessions_per_user=1
    )

    original = manager.create("alice")
    now[0] += 60

    replacement = manager.create("alice")

    assert manager.validate(original) is None
    assert manager.validate(replacement) == "alice"


def test_revocation_releases_capacity():
    manager = SessionManager(max_sessions_per_user=1)

    original = manager.create("alice")
    manager.revoke(original)

    replacement = manager.create("alice")

    assert manager.validate(replacement) == "alice"


def test_account_revocation_releases_capacity():
    manager = SessionManager(max_sessions_per_user=2)

    manager.create("alice")
    manager.create("alice")

    assert manager.revoke_all("alice") == 2

    manager.create("alice")
    manager.create("alice")

    assert len(manager.list_active("alice")) == 2


def test_rotation_does_not_consume_capacity():
    manager = SessionManager(max_sessions_per_user=1)

    original = manager.create(
        "alice", role=Role.AUDITOR
    )

    rotated = manager.rotate(original)

    assert manager.resolve_session(rotated) == (
        "alice", Role.AUDITOR
    )

    assert len(manager.list_active("alice")) == 1

    with pytest.raises(ValueError):
        manager.create("alice")


def test_invalid_session_limits():
    for limit in (0, -1, True, False, 1.5, "3", [], {}):
        with pytest.raises(ValueError):
            SessionManager(max_sessions_per_user=limit)


def test_concurrent_creation_respects_limit():
    manager = SessionManager(max_sessions_per_user=5)

    def create_session(_):
        try:
            return manager.create("alice")
        except ValueError as error:
            assert str(error) == "Active session limit reached"
            return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(create_session, range(100)))

    successful = [
        token for token in results
        if token is not None
    ]

    assert len(successful) == 5
    assert len(set(successful)) == 5
    assert len(manager.list_active("alice")) == 5
