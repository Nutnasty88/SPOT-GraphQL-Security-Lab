import unittest
from data_integrity import update_visibility


class DataIntegrityTests(unittest.TestCase):

    def setUp(self):
        self.record = {
            "owner": "alice",
            "activity": "Running",
            "visibility": "public"
        }

    def test_owner_update(self):
        updated = update_visibility(
            "alice", self.record, "private"
        )
        self.assertEqual(updated["visibility"], "private")

    def test_non_owner_denied(self):
        with self.assertRaises(PermissionError):
            update_visibility(
                "bob", self.record, "private"
            )

    def test_anonymous_denied(self):
        with self.assertRaises(PermissionError):
            update_visibility(
                None, self.record, "private"
            )

    def test_invalid_visibility(self):
        with self.assertRaises(ValueError):
            update_visibility(
                "alice", self.record, "invalid"
            )

    def test_original_preserved(self):
        update_visibility("alice", self.record, "private")
        self.assertEqual(self.record["visibility"], "public")

    def test_ownership_preserved(self):
        updated = update_visibility(
            "alice", self.record, "private"
        )
        self.assertEqual(updated["owner"], "alice")

    def test_activity_preserved(self):
        updated = update_visibility(
            "alice", self.record, "friends"
        )
        self.assertEqual(updated["activity"], "Running")


if __name__ == "__main__":
    unittest.main(verbosity=2)
