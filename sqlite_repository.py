import os
import sqlite3

from contextlib import closing
from data_integrity import update_visibility


class SQLiteRecordRepository:

    def __init__(self, database_path):
        self.database_path = os.fspath(database_path)

        if self.database_path in ("", ":memory:"):
            raise ValueError("A persistent database path is required")

        self.initialize()

    def _connect(self):
        connection = sqlite3.connect(
            self.database_path,
            timeout=5.0
        )

        connection.row_factory = sqlite3.Row

        return connection

    def initialize(self):
        with closing(self._connect()) as connection:
            with connection:
                connection.execute("BEGIN IMMEDIATE")

                connection.execute("""
                    CREATE TABLE IF NOT EXISTS workout_records (
                        record_id TEXT PRIMARY KEY NOT NULL,
                        owner TEXT NOT NULL,
                        activity TEXT NOT NULL,
                        visibility TEXT NOT NULL CHECK (
                            visibility IN (
                                'public', 'friends', 'private'
                            )
                        ),
                        CHECK (length(record_id) > 0),
                        CHECK (length(owner) > 0),
                        CHECK (length(activity) > 0)
                    )
                """)

                connection.execute("""
                    INSERT INTO workout_records (
                        record_id, owner, activity, visibility
                    )
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(record_id) DO NOTHING
                """, (
                    "workout-1", "alice", "Running", "private"
                ))

    def get(self, record_id):
        with closing(self._connect()) as connection:
            record = connection.execute("""
                SELECT owner, activity, visibility
                FROM workout_records
                WHERE record_id = ?
            """, (record_id,)).fetchone()

            return dict(record) if record is not None else None

    def change_visibility(
        self, record_id, viewer, visibility
    ):
        with closing(self._connect()) as connection:
            with connection:
                connection.execute("BEGIN IMMEDIATE")

                record = connection.execute("""
                    SELECT owner, activity, visibility
                    FROM workout_records
                    WHERE record_id = ?
                """, (record_id,)).fetchone()

                if record is None:
                    raise PermissionError("Access denied")

                updated = update_visibility(
                    viewer, dict(record), visibility
                )

                cursor = connection.execute("""
                    UPDATE workout_records
                    SET visibility = ?
                    WHERE record_id = ? AND owner = ?
                """, (
                    updated["visibility"],
                    record_id,
                    viewer
                ))

                if cursor.rowcount != 1:
                    raise PermissionError("Access denied")

                return updated
