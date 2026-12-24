import hashlib
import secrets
import time


class SessionManager:

    def __init__(self, ttl=900, clock=time.monotonic):
        if ttl <= 0:
            raise ValueError("TTL must be positive")

        self.ttl = ttl
        self.clock = clock
        self.sessions = {}

    def _digest(self, token):
        return hashlib.sha256(token.encode()).hexdigest()

    def create(self, user):
        if not user:
            raise ValueError("User required")

        token = secrets.token_urlsafe(32)

        self.sessions[self._digest(token)] = {
            "user": user,
            "expires": self.clock() + self.ttl
        }

        return token

    def validate(self, token):
        if not isinstance(token, str) or not token:
            return None

        key = self._digest(token)
        session = self.sessions.get(key)

        if session is None:
            return None

        if self.clock() >= session["expires"]:
            self.sessions.pop(key, None)
            return None

        return session["user"]

    def revoke(self, token):
        if isinstance(token, str):
            self.sessions.pop(self._digest(token), None)


if __name__ == "__main__":
    manager = SessionManager()

    token = manager.create("alice")

    assert manager.validate(token) == "alice"
    print("PASS: Valid session")

    manager.revoke(token)

    assert manager.validate(token) is None
    print("PASS: Revoked session denied")

    print("Session manager operational")
