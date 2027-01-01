from audit_log import EVENTS, OUTCOMES


def test_event_policy_is_immutable():
    assert isinstance(EVENTS, frozenset)


def test_outcome_policy_is_immutable():
    assert isinstance(OUTCOMES, frozenset)


def test_approved_event_policy():
    assert EVENTS == frozenset({
        "profile_access",
        "record_read",
        "visibility_change",
        "mutation_preflight"
    })


def test_approved_outcome_policy():
    assert OUTCOMES == frozenset({
        "allowed",
        "denied",
        "rejected"
    })
