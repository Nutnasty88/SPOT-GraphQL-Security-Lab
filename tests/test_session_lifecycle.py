from concurrent.futures import ThreadPoolExecutor

from session_manager import SessionManager
from role_policy import Role


def test_purge_empty_store():
    manager = SessionManager()

    assert manager.purge_expired() == 0


def test_purge_expired_sessions():
    now = [1000]
    manager = SessionManager(
        ttl=60,
        clock=lambda: now[0]
    )

    manager.create("alice")
    manager.create("bob")

    now[0] += 60

    assert manager.purge_expired() == 2
    assert manager.sessions == {}


def test_purge_preserves_active_sessions():
    now = [1000]
    manager = SessionManager(
        ttl=60,
        clock=lambda: now[0]
    )

    expired = manager.create("alice")

    now[0] += 30

    active = manager.create(
        "bob", role=Role.AUDITOR
    )

    now[0] += 30

    assert manager.purge_expired() == 1
    assert manager.resolve_session(expired) is None
    assert manager.resolve_session(active) == (
        "bob", Role.AUDITOR
    )


def test_purge_is_idempotent():
    now = [1000]
    manager = SessionManager(
        ttl=60,
        clock=lambda: now[0]
    )

    manager.create("alice")
    now[0] += 60

    assert manager.purge_expired() == 1
    assert manager.purge_expired() == 0


def test_concurrent_session_creation():
    manager = SessionManager()

    def create_session(index):
        user = f"user-{index}"
        token = manager.create(user)

        assert manager.validate(token) == user

        return token

    with ThreadPoolExecutor(max_workers=8) as pool:
        tokens = list(
            pool.map(create_session, range(100))
        )

    assert len(set(tokens)) == 100
    assert len(manager.sessions) == 100


def test_concurrent_session_revocation():
    manager = SessionManager()

    tokens = [
        manager.create(f"user-{index}")
        for index in range(100)
    ]

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(manager.revoke, tokens))

    assert all(
        manager.validate(token) is None
        for token in tokens
    )

    assert manager.sessions == {}
