from collections import Counter

from audit_log import EVENTS, OUTCOMES


def summarize_events(entries):
    counts = Counter()
    invalid = 0

    for entry in entries:
        if not isinstance(entry, dict):
            invalid += 1
            continue

        event = entry.get("event")
        outcome = entry.get("outcome")

        if (
            not isinstance(event, str)
            or not isinstance(outcome, str)
            or event not in EVENTS
            or outcome not in OUTCOMES
        ):
            invalid += 1
            continue

        counts[(event, outcome)] += 1

    return {
        "accepted": sum(counts.values()),
        "invalid": invalid,
        "events": {
            event: {
                outcome: counts[(event, outcome)]
                for outcome in sorted(OUTCOMES)
            }
            for event in sorted(EVENTS)
        }
    }


def summarize_validated_events(entries):
    from audit_validation import valid_audit_entry

    validated = (
        entry if valid_audit_entry(entry) else None
        for entry in entries
    )

    return summarize_events(validated)
