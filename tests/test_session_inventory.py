import pytest

from session_manager import SessionManager
from role_policy import Role


def test_empty_inventory():
    manager = SessionManager()

    assert manager.list_active("alice") == []


def test_inventory_returns_active_roles():
    manager = SessionManager(
        ttl=60,
        clock=lambda: 1000
    )

    manager.create("alice", role=Role.MEMBER)
    manager.create("alice", role=Role.AUDITOR)

    assert manager.list_active("alice") == [
        {"role": "member", "remaining_seconds": 60},
        {"role": "auditor", "remaining_seconds": 60}
    ]


def test_inventory_preserves_account_isolation():
    manager = SessionManager()

    manager.create("alice", role=Role.MEMBER)
    manager.create("bob", role=Role.AUDITOR)

    inventory = manager.list_active("alice")

    assert len(inventory) == 1
    assert inventory[0]["role"] == "member"


def test_inventory_excludes_expired_sessions():
    now = [1000]

    manager = SessionManager(
        ttl=60,
        clock=lambda: now[0]
    )

    manager.create("alice")
    now[0] += 60

    manager.create("alice", role=Role.AUDITOR)

    inventory = manager.list_active("alice")

    assert len(inventory) == 1
    assert inventory[0]["role"] == "auditor"


def test_inventory_excludes_revoked_sessions():
    manager = SessionManager()
    token = manager.create("alice")

    manager.revoke(token)

    assert manager.list_active("alice") == []


def test_inventory_excludes_credentials():
    manager = SessionManager()

    token = manager.create("alice")
    digest = manager._digest(token)

    inventory = manager.list_active("alice")

    assert len(inventory) == 1
    assert set(inventory[0]) == {
        "role",
        "remaining_seconds"
    }

    assert token not in repr(inventory)
    assert digest not in repr(inventory)


def test_inventory_does_not_expose_mutable_records():
    manager = SessionManager()

    token = manager.create("alice")
    inventory = manager.list_active("alice")

    inventory[0]["role"] = "auditor"
    inventory.clear()

    assert manager.resolve_session(token) == (
        "alice", Role.MEMBER
    )

    assert len(manager.list_active("alice")) == 1


def test_inventory_rejects_invalid_users():
    manager = SessionManager()

    for user in (None, "", 123, [], {}):
        with pytest.raises(ValueError):
            manager.list_active(user)
