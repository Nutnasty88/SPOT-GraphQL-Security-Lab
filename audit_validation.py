import re

from datetime import datetime, timedelta
from audit_log import EVENTS, OUTCOMES


REQUIRED_FIELDS = {"timestamp", "event", "outcome"}
OPTIONAL_FIELDS = {"reference"}


def valid_audit_entry(entry):
    if not isinstance(entry, dict):
        return False

    fields = set(entry)

    if not REQUIRED_FIELDS.issubset(fields):
        return False

    if fields - REQUIRED_FIELDS - OPTIONAL_FIELDS:
        return False

    event = entry["event"]
    outcome = entry["outcome"]

    if not isinstance(event, str) or event not in EVENTS:
        return False

    if not isinstance(outcome, str) or outcome not in OUTCOMES:
        return False

    timestamp = entry["timestamp"]

    if not isinstance(timestamp, str):
        return False

    try:
        parsed = datetime.fromisoformat(timestamp)
    except ValueError:
        return False

    if parsed.utcoffset() != timedelta(0):
        return False

    if "reference" in entry:
        reference = entry["reference"]

        if not isinstance(reference, str):
            return False

        if not re.fullmatch(r"[0-9a-f]{32}", reference):
            return False

    return True
