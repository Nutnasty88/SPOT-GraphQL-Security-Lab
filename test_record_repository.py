import unittest

from record_repository import InMemoryRecordRepository


class RecordRepositoryTests(unittest.TestCase):

    def setUp(self):
        self.repository = InMemoryRecordRepository()
        self.record_id = "workout-1"

        self.original = self.repository.get(
            self.record_id
        )

    def assert_unchanged(self):
        self.assertEqual(
            self.repository.get(self.record_id),
            self.original
        )

    def test_default_record_initialized(self):
        self.assertEqual(self.original["owner"], "alice")
        self.assertEqual(
            self.original["visibility"], "private"
        )

    def test_missing_record_returns_none(self):
        self.assertIsNone(
            self.repository.get("missing")
        )

    def test_read_returns_independent_copy(self):
        record = self.repository.get(self.record_id)
        record["visibility"] = "public"
        self.assert_unchanged()

    def test_constructor_copies_input(self):
        records = {
            self.record_id: dict(self.original)
        }

        repository = InMemoryRecordRepository(records)

        records[self.record_id]["owner"] = "bob"

        self.assertEqual(
            repository.get(self.record_id)["owner"],
            "alice"
        )

    def test_owner_update_preserves_integrity(self):
        updated = self.repository.change_visibility(
            self.record_id, "alice", "public"
        )

        self.assertEqual(updated["visibility"], "public")
        self.assertEqual(
            updated["owner"], self.original["owner"]
        )
        self.assertEqual(
            updated["activity"], self.original["activity"]
        )

    def test_unauthorized_update_denied(self):
        for viewer in ["bob", None]:
            with self.subTest(viewer=viewer):
                with self.assertRaises(PermissionError):
                    self.repository.change_visibility(
                        self.record_id, viewer, "public"
                    )

                self.assert_unchanged()

    def test_invalid_visibility_rejected(self):
        with self.assertRaises(ValueError):
            self.repository.change_visibility(
                self.record_id, "alice", "unknown"
            )

        self.assert_unchanged()

    def test_missing_record_update_denied(self):
        with self.assertRaises(PermissionError):
            self.repository.change_visibility(
                "missing", "alice", "public"
            )

        self.assert_unchanged()

    def test_update_returns_independent_copy(self):
        updated = self.repository.change_visibility(
            self.record_id, "alice", "public"
        )

        updated["owner"] = "bob"

        self.assertEqual(
            self.repository.get(self.record_id)["owner"],
            "alice"
        )

    def test_repository_instances_are_isolated(self):
        second = InMemoryRecordRepository()

        self.repository.change_visibility(
            self.record_id, "alice", "public"
        )

        self.assertEqual(
            second.get(self.record_id)["visibility"],
            "private"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
