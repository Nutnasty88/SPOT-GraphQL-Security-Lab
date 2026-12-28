from session_manager import SessionManager
from access_policy import can_view
from record_repository import InMemoryRecordRepository, RecordRepository
from safe_errors import format_error
from role_policy import Role, Permission, has_permission
from audit_reader import summarize_audit_file


class SecurityCore:

    def __init__(
        self,
        repository: RecordRepository | None = None,
        *,
        audit_file=None
    ):
        self.sessions = SessionManager()

        self.repository = (
            InMemoryRecordRepository()
            if repository is None
            else repository
        )

        self.friends = {"alice": ["bob"]}
        self._audit_file = audit_file

    def read_audit_summary(self, token):
        session = self.sessions.resolve_session(token)

        if session is None:
            return {"error": format_error(PermissionError())}

        _, role = session

        if not has_permission(
            role, Permission.READ_AUDIT_SUMMARY
        ):
            return {"error": format_error(PermissionError())}

        if self._audit_file is None:
            return {"error": format_error(RuntimeError())}

        try:
            summary = summarize_audit_file(self._audit_file)
            return {"data": summary}

        except (ValueError, OSError):
            return {"error": format_error(RuntimeError())}

    def read_profile(self, token):
        session = self.sessions.resolve_session(token)

        if session is None:
            return {"error": format_error(PermissionError())}

        user, role = session

        if not has_permission(role, Permission.READ_PROFILE):
            return {"error": format_error(PermissionError())}

        return {"data": {"username": user}}

    def read_record(self, token, record_id):
        if token is None:
            user, role = None, Role.GUEST
        else:
            session = self.sessions.resolve_session(token)

            if session is None:
                return {"error": format_error(PermissionError())}

            user, role = session

        record = self.repository.get(record_id)

        if record is not None:
            permission = (
                Permission.READ_PUBLIC
                if record["visibility"] == "public"
                else Permission.READ_RECORD
            )

            if not has_permission(role, permission):
                return {"error": format_error(PermissionError())}

        if record is None or not can_view(
            user,
            record["owner"],
            record["visibility"],
            self.friends.get(record["owner"], [])
        ):
            return {"error": format_error(PermissionError())}

        return {"data": dict(record)}

    def change_visibility(self, token, record_id, visibility):
        try:
            session = self.sessions.resolve_session(token)

            if session is None:
                raise PermissionError("Access denied")

            user, role = session

            if not has_permission(
                role, Permission.UPDATE_OWN_RECORD
            ):
                raise PermissionError("Access denied")

            updated = self.repository.change_visibility(
                record_id, user, visibility
            )
            return {"data": dict(updated)}

        except (PermissionError, ValueError) as error:
            return {"error": format_error(error)}


if __name__ == "__main__":
    core = SecurityCore()
    token = core.sessions.create("alice")

    result = core.read_record(token, "workout-1")
    assert result["data"]["owner"] == "alice"
    print("PASS: Authenticated record access")

    result = core.change_visibility(
        token, "workout-1", "friends"
    )
    assert result["data"]["visibility"] == "friends"
    print("PASS: Authorized privacy update")

    core.sessions.revoke(token)

    result = core.read_record(token, "workout-1")
    assert result["error"]["message"] == "Access denied"
    print("PASS: Revoked session denied")

    print("\n3/3 security core checks passed")
