from session_manager import SessionManager
from access_policy import can_view
from record_repository import InMemoryRecordRepository, RecordRepository
from safe_errors import format_error


class SecurityCore:

    def __init__(self, repository: RecordRepository | None = None):
        self.sessions = SessionManager()

        self.repository = (
            InMemoryRecordRepository()
            if repository is None
            else repository
        )

        self.friends = {"alice": ["bob"]}

    def read_record(self, token, record_id):
        user = self.sessions.validate(token)

        if token is not None and user is None:
            return {"error": format_error(PermissionError())}

        record = self.repository.get(record_id)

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
            user = self.sessions.validate(token)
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
