import hashlib
import secrets
import time
from threading import RLock

from role_policy import Role


class SessionManager:

    def __init__(
        self,
        ttl=900,
        clock=time.monotonic,
        *,
        max_sessions_per_user=None
    ):
        if ttl <= 0:
            raise ValueError("TTL must be positive")

        if max_sessions_per_user is not None:
            if (
                type(max_sessions_per_user) is not int
                or max_sessions_per_user <= 0
            ):
                raise ValueError("Session limit must be a positive integer")

        self.max_sessions_per_user = max_sessions_per_user
        self.ttl = ttl
        self.clock = clock
        self.sessions = {}
        self._lock = RLock()

    def _digest(self, token):
        return hashlib.sha256(token.encode()).hexdigest()

    def create(self, user, *, role=Role.MEMBER):
        if not user:
            raise ValueError("User required")

        if not isinstance(role, Role):
            raise ValueError("Invalid role")

        with self._lock:
            now = self.clock()

            if self.max_sessions_per_user is not None:
                active_count = sum(
                    1
                    for session in self.sessions.values()
                    if session["user"] == user
                    and session["expires"] > now
                )

                if active_count >= self.max_sessions_per_user:
                    raise ValueError("Active session limit reached")

            token = secrets.token_urlsafe(32)

            self.sessions[self._digest(token)] = {
                "user": user,
                "role": role,
                "expires": now + self.ttl
            }

            return token

    def resolve_session(self, token):
        if not isinstance(token, str) or not token:
            return None

        with self._lock:
            key = self._digest(token)
            session = self.sessions.get(key)

            if session is None:
                return None

            if self.clock() >= session["expires"]:
                self.sessions.pop(key, None)
                return None

            return (session["user"], session["role"])

    def validate(self, token):
        session = self.resolve_session(token)
        return session[0] if session else None

    def revoke(self, token):
        if isinstance(token, str):
            with self._lock:
                self.sessions.pop(self._digest(token), None)

    def rotate(self, token):
        """Replace a valid token without extending its lifetime."""

        if not isinstance(token, str) or not token:
            return None

        with self._lock:
            old_key = self._digest(token)
            session = self.sessions.get(old_key)

            if session is None:
                return None

            if self.clock() >= session["expires"]:
                self.sessions.pop(old_key, None)
                return None

            while True:
                new_token = secrets.token_urlsafe(32)
                new_key = self._digest(new_token)

                if new_key not in self.sessions:
                    break

            self.sessions[new_key] = dict(session)
            self.sessions.pop(old_key)

            return new_token

    def revoke_all(self, user):
        """Remove all sessions belonging to a specified user."""

        if not isinstance(user, str) or not user:
            raise ValueError("Valid user required")

        with self._lock:
            matching = [
                key
                for key, session in self.sessions.items()
                if session["user"] == user
            ]

            for key in matching:
                self.sessions.pop(key, None)

            return len(matching)

    def list_active(self, user):
        """Return credential-free metadata for active user sessions."""

        if not isinstance(user, str) or not user:
            raise ValueError("Valid user required")

        with self._lock:
            now = self.clock()

            return [
                {
                    "role": session["role"].value,
                    "remaining_seconds": session["expires"] - now
                }
                for session in self.sessions.values()
                if session["user"] == user
                and session["expires"] > now
            ]

    def purge_expired(self):
        """Remove expired sessions and return the removal count."""

        with self._lock:
            now = self.clock()

            expired = [
                key
                for key, session in self.sessions.items()
                if now >= session["expires"]
            ]

            for key in expired:
                self.sessions.pop(key, None)

            return len(expired)


if __name__ == "__main__":
    manager = SessionManager()

    token = manager.create("alice")

    assert manager.validate(token) == "alice"
    print("PASS: Valid session")

    manager.revoke(token)

    assert manager.validate(token) is None
    print("PASS: Revoked session denied")

    print("Session manager operational")
