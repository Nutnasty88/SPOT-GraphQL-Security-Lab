import json

from pathlib import Path
from audit_summary import summarize_validated_events


MAX_LOG_BYTES = 1048576


def summarize_jsonl(raw):
    if not isinstance(raw, bytes):
        raise ValueError("Audit data must be bytes")

    if len(raw) > MAX_LOG_BYTES:
        raise ValueError("Audit file exceeds size limit")

    def entries():
        for line in raw.splitlines():
            if not line.strip():
                continue

            try:
                yield json.loads(line.decode("utf-8"))
            except (UnicodeDecodeError, ValueError, RecursionError):
                yield None

    return summarize_validated_events(entries())


def summarize_audit_file(file_path):
    path = Path(file_path)

    if path.is_symlink() or not path.is_file():
        raise ValueError("A regular audit file is required")

    with path.open("rb") as handle:
        raw = handle.read(MAX_LOG_BYTES + 1)

    return summarize_jsonl(raw)
