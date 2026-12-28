from concurrent.futures import ThreadPoolExecutor

from session_manager import SessionManager
from role_policy import Role


def test_rotation_replaces_token():
    manager = SessionManager()
    original = manager.create("alice")

    rotated = manager.rotate(original)

    assert rotated is not None
    assert rotated != original
    assert manager.validate(original) is None
    assert manager.validate(rotated) == "alice"
    assert len(manager.sessions) == 1


def test_rotation_preserves_role():
    manager = SessionManager()

    original = manager.create(
        "alice", role=Role.AUDITOR
    )

    rotated = manager.rotate(original)

    assert manager.resolve_session(rotated) == (
        "alice", Role.AUDITOR
    )


def test_rotation_preserves_expiration():
    now = [1000]
    manager = SessionManager(
        ttl=60,
        clock=lambda: now[0]
    )

    original = manager.create("alice")

    now[0] += 30
    rotated = manager.rotate(original)

    assert manager.validate(rotated) == "alice"

    now[0] += 30

    assert manager.validate(rotated) is None


def test_expired_token_cannot_rotate():
    now = [1000]
    manager = SessionManager(
        ttl=60,
        clock=lambda: now[0]
    )

    original = manager.create("alice")
    now[0] += 60

    assert manager.rotate(original) is None
    assert manager.sessions == {}


def test_revoked_token_cannot_rotate():
    manager = SessionManager()
    original = manager.create("alice")

    manager.revoke(original)

    assert manager.rotate(original) is None


def test_invalid_token_cannot_rotate():
    manager = SessionManager()

    for token in (None, "", 123, "unknown", [], {}):
        assert manager.rotate(token) is None

    assert manager.sessions == {}


def test_rotation_preserves_other_sessions():
    manager = SessionManager()

    alice = manager.create("alice")
    bob = manager.create("bob")

    rotated = manager.rotate(alice)

    assert manager.validate(rotated) == "alice"
    assert manager.validate(alice) is None
    assert manager.validate(bob) == "bob"


def test_concurrent_rotation_has_single_winner():
    manager = SessionManager()
    original = manager.create("alice")

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(
            pool.map(
                manager.rotate,
                [original] * 100
            )
        )

    successful = [
        token for token in results
        if token is not None
    ]

    assert len(successful) == 1
    assert manager.validate(original) is None
    assert manager.validate(successful[0]) == "alice"
    assert len(manager.sessions) == 1
