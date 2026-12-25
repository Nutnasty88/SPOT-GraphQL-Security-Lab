import unittest
from security_core import SecurityCore


class SecurityCoreTests(unittest.TestCase):

    def setUp(self):
        self.core = SecurityCore()
        self.alice = self.core.sessions.create("alice")
        self.bob = self.core.sessions.create("bob")
        self.record = "workout-1"

    def test_owner_read(self):
        result = self.core.read_record(
            self.alice, self.record
        )
        self.assertIn("data", result)

    def test_private_record_protected(self):
        result = self.core.read_record(
            self.bob, self.record
        )
        self.assertNotIn("data", result)

    def test_authorized_visibility_change(self):
        result = self.core.change_visibility(
            self.alice, self.record, "friends"
        )
        self.assertEqual(
            result["data"]["visibility"], "friends"
        )

    def test_friend_visibility(self):
        self.core.change_visibility(
            self.alice, self.record, "friends"
        )
        result = self.core.read_record(
            self.bob, self.record
        )
        self.assertIn("data", result)

    def test_revoked_session(self):
        self.core.sessions.revoke(self.alice)
        result = self.core.read_record(
            self.alice, self.record
        )
        self.assertNotIn("data", result)

    def test_denied_update_preserves_record(self):
        before = dict(self.core.repository.get(self.record))

        result = self.core.change_visibility(
            self.bob, self.record, "public"
        )

        self.assertIn("error", result)
        self.assertEqual(
            self.core.repository.get(self.record), before
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
