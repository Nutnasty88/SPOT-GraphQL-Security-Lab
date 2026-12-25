from threading import RLock
from typing import Protocol

from data_integrity import update_visibility


class RecordRepository(Protocol):

    def get(
        self, record_id: str
    ) -> dict[str, str] | None:
        ...

    def change_visibility(
        self,
        record_id: str,
        viewer: str | None,
        visibility: str
    ) -> dict[str, str]:
        ...


class InMemoryRecordRepository:

    def __init__(self, records=None):
        if records is None:
            records = {
                "workout-1": {
                    "owner": "alice",
                    "activity": "Running",
                    "visibility": "private"
                }
            }

        self._records = {
            record_id: dict(record)
            for record_id, record in records.items()
        }

        self._lock = RLock()

    def get(self, record_id):
        with self._lock:
            record = self._records.get(record_id)

            if record is None:
                return None

            return dict(record)

    def change_visibility(
        self, record_id, viewer, visibility
    ):
        with self._lock:
            record = self._records.get(record_id)

            if record is None:
                raise PermissionError("Access denied")

            updated = update_visibility(
                viewer, record, visibility
            )

            self._records[record_id] = updated

            return dict(updated)
