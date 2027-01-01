from unittest.mock import patch

import pytest

from audit_log import record_event


@pytest.mark.parametrize(
    "invalid",
    [None, True, 42, 1.5, [], {}, b"allowed"]
)
def test_invalid_event_type_rejected(invalid):
    with patch("audit_log.logger.info") as emit:
        with pytest.raises(
            ValueError, match="Unsupported audit event"
        ):
            record_event(invalid, "allowed")

        emit.assert_not_called()


@pytest.mark.parametrize(
    "invalid",
    [None, True, 42, 1.5, [], {}, b"allowed"]
)
def test_invalid_outcome_type_rejected(invalid):
    with patch("audit_log.logger.info") as emit:
        with pytest.raises(
            ValueError, match="Unsupported audit outcome"
        ):
            record_event("profile_access", invalid)

        emit.assert_not_called()
