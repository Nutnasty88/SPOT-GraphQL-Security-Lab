import pytest

from role_policy import Role, Permission, has_permission


@pytest.mark.parametrize("role,allowed", [
    (Role.GUEST, {"READ_PUBLIC"}),
    (Role.MEMBER, {
        "READ_PUBLIC",
        "READ_PROFILE",
        "READ_RECORD",
        "UPDATE_OWN_RECORD",
    }),
    (Role.AUDITOR, {
        "READ_PUBLIC",
        "READ_PROFILE",
        "READ_AUDIT_SUMMARY",
    }),
])
@pytest.mark.parametrize("permission", list(Permission))
def test_permission_matrix(role, allowed, permission):
    assert has_permission(role, permission) == (
        permission.name in allowed
    )


@pytest.mark.parametrize("role", [
    None, "", "admin", "member", 123, [], {}
])
def test_invalid_role_denied(role):
    assert not has_permission(role, Permission.READ_PUBLIC)


@pytest.mark.parametrize("permission", [
    None, "", "read_public", "delete_all", 123, [], {}
])
def test_invalid_permission_denied(permission):
    assert not has_permission(Role.MEMBER, permission)
