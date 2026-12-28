import unittest
from access_policy import can_view


class PrivacyTests(unittest.TestCase):

    def test_public_to_private(self):
        self.assertTrue(
            can_view("bob", "alice", "public", [])
        )
        self.assertFalse(
            can_view("bob", "alice", "private", [])
        )

    def test_friend_removed(self):
        self.assertTrue(
            can_view("bob", "alice", "friends", ["bob"])
        )
        self.assertFalse(
            can_view("bob", "alice", "friends", [])
        )

    def test_anonymous_private(self):
        self.assertFalse(
            can_view(None, "alice", "private", [])
        )

    def test_unknown_visibility(self):
        self.assertFalse(
            can_view("bob", "alice", "invalid", [])
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
