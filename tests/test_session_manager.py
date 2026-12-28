import unittest
from session_manager import SessionManager


class SessionTests(unittest.TestCase):

    def setUp(self):
        self.now = 1000
        self.manager = SessionManager(
            ttl=60,
            clock=lambda: self.now
        )

    def test_valid_session(self):
        token = self.manager.create("alice")
        self.assertEqual(
            self.manager.validate(token), "alice"
        )

    def test_expired_session(self):
        token = self.manager.create("alice")
        self.now += 60
        self.assertIsNone(self.manager.validate(token))

    def test_revoked_session(self):
        token = self.manager.create("alice")
        self.manager.revoke(token)
        self.assertIsNone(self.manager.validate(token))

    def test_unknown_token(self):
        self.assertIsNone(
            self.manager.validate("invalid-token")
        )

    def test_empty_token(self):
        self.assertIsNone(self.manager.validate(""))

    def test_unique_tokens(self):
        first = self.manager.create("alice")
        second = self.manager.create("alice")
        self.assertNotEqual(first, second)

    def test_identity_isolation(self):
        alice = self.manager.create("alice")
        bob = self.manager.create("bob")

        self.assertEqual(
            self.manager.validate(alice), "alice"
        )
        self.assertEqual(
            self.manager.validate(bob), "bob"
        )

    def test_raw_token_not_stored_as_key(self):
        token = self.manager.create("alice")
        self.assertNotIn(token, self.manager.sessions)


if __name__ == "__main__":
    unittest.main(verbosity=2)
