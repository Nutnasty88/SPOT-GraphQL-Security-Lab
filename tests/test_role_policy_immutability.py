"""Regression tests for immutable role permissions."""

import pytest

from role_policy import Role, Permission, ROLE_PERMISSIONS


def test_permission_mapping_is_immutable():
    with pytest.raises(TypeError):
        ROLE_PERMISSIONS[Role.GUEST] = frozenset()


def test_permission_sets_are_immutable():
    for permissions in ROLE_PERMISSIONS.values():
        assert isinstance(permissions, frozenset)


def test_guest_permissions_remain_restricted():
    assert ROLE_PERMISSIONS[Role.GUEST] == frozenset({
        Permission.READ_PUBLIC,
    })
