"""Centralized role permissions for the SPOT local security lab."""

from enum import Enum
from types import MappingProxyType


class Role(Enum):
    GUEST = "guest"
    MEMBER = "member"
    AUDITOR = "auditor"


class Permission(Enum):
    READ_PUBLIC = "read_public"
    READ_PROFILE = "read_profile"
    READ_RECORD = "read_record"
    UPDATE_OWN_RECORD = "update_own_record"
    READ_AUDIT_SUMMARY = "read_audit_summary"


ROLE_PERMISSIONS = MappingProxyType({
    Role.GUEST: frozenset({
        Permission.READ_PUBLIC,
    }),
    Role.MEMBER: frozenset({
        Permission.READ_PUBLIC,
        Permission.READ_PROFILE,
        Permission.READ_RECORD,
        Permission.UPDATE_OWN_RECORD,
    }),
    Role.AUDITOR: frozenset({
        Permission.READ_PUBLIC,
        Permission.READ_PROFILE,
        Permission.READ_AUDIT_SUMMARY,
    }),
})


def has_permission(role, permission):
    """Deny unknown roles and permissions."""

    if not isinstance(role, Role):
        return False

    if not isinstance(permission, Permission):
        return False

    return permission in ROLE_PERMISSIONS.get(
        role, frozenset()
    )
