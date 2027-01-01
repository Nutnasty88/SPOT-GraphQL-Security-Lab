import json
import logging
import re

from datetime import datetime, timezone


logger = logging.getLogger("spot.security.audit")

EVENTS = frozenset({
    "profile_access",
    "record_read",
    "visibility_change",
    "mutation_preflight"
})

OUTCOMES = frozenset({
    "allowed",
    "denied",
    "rejected"
})


def record_event(event, outcome, reference=None):
    if not isinstance(event, str) or event not in EVENTS:
        raise ValueError("Unsupported audit event")

    if not isinstance(outcome, str) or outcome not in OUTCOMES:
        raise ValueError("Unsupported audit outcome")

    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": event,
        "outcome": outcome
    }

    if reference is not None:
        if (
            not isinstance(reference, str)
            or not re.fullmatch(r"[0-9a-f]{32}", reference)
        ):
            raise ValueError("Invalid audit reference")

        entry["reference"] = reference

    logger.info(json.dumps(entry, sort_keys=True))


def record_error(event, error):
    outcome = (
        "denied"
        if error["message"] == "Access denied"
        else "rejected"
    )

    record_event(
        event,
        outcome,
        reference=error["reference"]
    )
