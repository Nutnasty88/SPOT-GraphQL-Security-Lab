from concurrent.futures import ThreadPoolExecutor

import pytest

from session_manager import SessionManager
from role_policy import Role


def test_revoke_all_removes_user_sessions():
    manager = SessionManager()

    tokens = [
        manager.create("alice")
        for _ in range(5)
    ]

    assert manager.revoke_all("alice") == 5

    assert all(
        manager.validate(token) is None
        for token in tokens
    )

    assert manager.sessions == {}


def test_revoke_all_preserves_other_users():
    manager = SessionManager()

    alice = manager.create("alice")
    bob = manager.create("bob")
    charlie = manager.create("charlie")

    assert manager.revoke_all("alice") == 1

    assert manager.validate(alice) is None
    assert manager.validate(bob) == "bob"
    assert manager.validate(charlie) == "charlie"


def test_revoke_all_covers_all_roles():
    manager = SessionManager()

    tokens = [
        manager.create("alice", role=role)
        for role in Role
    ]

    assert manager.revoke_all("alice") == len(Role)

    assert all(
        manager.resolve_session(token) is None
        for token in tokens
    )


def test_revoke_all_unknown_user():
    manager = SessionManager()
    token = manager.create("alice")

    assert manager.revoke_all("unknown") == 0
    assert manager.validate(token) == "alice"


def test_revoke_all_is_idempotent():
    manager = SessionManager()
    manager.create("alice")

    assert manager.revoke_all("alice") == 1
    assert manager.revoke_all("alice") == 0


def test_revoke_all_invalid_user():
    manager = SessionManager()
    token = manager.create("alice")

    for user in (None, "", 123, [], {}):
        with pytest.raises(ValueError):
            manager.revoke_all(user)

    assert manager.validate(token) == "alice"


def test_revoke_all_includes_expired_sessions():
    now = [1000]

    manager = SessionManager(
        ttl=60,
        clock=lambda: now[0]
    )

    manager.create("alice")
    now[0] += 60

    manager.create("alice")

    assert manager.revoke_all("alice") == 2
    assert manager.sessions == {}


def test_concurrent_revoke_all():
    manager = SessionManager()

    for _ in range(100):
        manager.create("alice")

    bob = manager.create("bob")

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(
            pool.map(
                manager.revoke_all,
                ["alice"] * 20
            )
        )

    assert sum(results) == 100
    assert manager.validate(bob) == "bob"
    assert len(manager.sessions) == 1
