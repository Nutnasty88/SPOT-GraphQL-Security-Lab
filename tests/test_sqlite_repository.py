import sqlite3
import unittest

from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from sqlite_repository import SQLiteRecordRepository


class SQLiteRepositoryTests(unittest.TestCase):

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        self.directory = Path(directory.name)
        self.database = self.directory / "lab.sqlite3"

        self.repository = SQLiteRecordRepository(
            self.database
        )

        self.record_id = "workout-1"
        self.original = self.repository.get(self.record_id)

    def assert_unchanged(self):
        self.assertEqual(
            self.repository.get(self.record_id),
            self.original
        )

    def test_default_record_initialized(self):
        self.assertTrue(self.database.is_file())
        self.assertEqual(self.original["owner"], "alice")
        self.assertEqual(
            self.original["visibility"], "private"
        )

    def test_missing_record_returns_none(self):
        self.assertIsNone(
            self.repository.get("missing")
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

    def test_visibility_persisted_across_reopening(self):
        self.repository.change_visibility(
            self.record_id, "alice", "friends"
        )

        reopened = SQLiteRecordRepository(self.database)

        self.assertEqual(
            reopened.get(self.record_id)["visibility"],
            "friends"
        )

    def test_read_returns_independent_copy(self):
        record = self.repository.get(self.record_id)
        record["owner"] = "bob"

        self.assert_unchanged()

    def test_separate_databases_are_isolated(self):
        second = SQLiteRecordRepository(
            self.directory / "second.sqlite3"
        )

        self.repository.change_visibility(
            self.record_id, "alice", "public"
        )

        self.assertEqual(
            second.get(self.record_id)["visibility"],
            "private"
        )

    def test_database_visibility_constraint(self):
        with self.assertRaises(sqlite3.IntegrityError):
            with closing(
                sqlite3.connect(self.database)
            ) as connection:
                with connection:
                    connection.execute(
                        "UPDATE workout_records "
                        "SET visibility = ? WHERE record_id = ?",
                        ("unknown", self.record_id)
                    )

        self.assert_unchanged()

    def test_database_required_field_constraint(self):
        with self.assertRaises(sqlite3.IntegrityError):
            with closing(
                sqlite3.connect(self.database)
            ) as connection:
                with connection:
                    connection.execute(
                        "UPDATE workout_records "
                        "SET owner = ? WHERE record_id = ?",
                        (None, self.record_id)
                    )

        self.assert_unchanged()

    def test_database_integrity_check(self):
        with closing(
            sqlite3.connect(self.database)
        ) as connection:
            result = connection.execute(
                "PRAGMA integrity_check"
            ).fetchone()

        self.assertEqual(result[0], "ok")


if __name__ == "__main__":
    unittest.main(verbosity=2)
