import hashlib
import secrets
import time
from threading import RLock

from role_policy import Role


class SessionManager:

    def __init__(self, ttl=900, clock=time.monotonic):
        if ttl <= 0:
            raise ValueError("TTL must be positive")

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
            token = secrets.token_urlsafe(32)

            self.sessions[self._digest(token)] = {
                "user": user,
                "role": role,
                "expires": self.clock() + self.ttl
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
