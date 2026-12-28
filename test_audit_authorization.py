import json
from unittest.mock import patch

import pytest

from audit_reader import MAX_LOG_BYTES
from security_core import SecurityCore
from role_policy import Role


@pytest.fixture
def audit_file(tmp_path):
    path = tmp_path / "audit.jsonl"

    entry = {
        "timestamp": "2026-12-27T23:00:00+00:00",
        "event": "profile_access",
        "outcome": "allowed"
    }

    path.write_text(json.dumps(entry) + "\n")
    return path


@pytest.mark.parametrize("role,allowed", [
    (Role.GUEST, False),
    (Role.MEMBER, False),
    (Role.AUDITOR, True),
])
def test_audit_role_matrix(audit_file, role, allowed):
    core = SecurityCore(audit_file=audit_file)
    token = core.sessions.create("alice", role=role)

    with patch(
        "security_core.summarize_audit_file",
        wraps=__import__(
            "audit_reader"
        ).summarize_audit_file
    ) as reader:

        result = core.read_audit_summary(token)

        if allowed:
            reader.assert_called_once_with(audit_file)
            assert result["data"]["accepted"] == 1
            assert result["data"]["invalid"] == 0
            assert "timestamp" not in result["data"]
        else:
            reader.assert_not_called()
            assert "data" not in result
            assert result["error"]["message"] == "Access denied"


@pytest.mark.parametrize("state", [
    "anonymous", "unknown", "revoked", "expired"
])
def test_invalid_audit_sessions(audit_file, state):
    core = SecurityCore(audit_file=audit_file)

    now = [1000]
    core.sessions.clock = lambda: now[0]

    token = core.sessions.create(
        "alice", role=Role.AUDITOR
    )

    if state == "anonymous":
        token = None
    elif state == "unknown":
        token = "invalid"
    elif state == "revoked":
        core.sessions.revoke(token)
    elif state == "expired":
        now[0] += core.sessions.ttl

    with patch(
        "security_core.summarize_audit_file"
    ) as reader:

        result = core.read_audit_summary(token)

        reader.assert_not_called()
        assert "data" not in result
        assert result["error"]["message"] == "Access denied"


def test_unconfigured_audit_source():
    core = SecurityCore()
    token = core.sessions.create(
        "alice", role=Role.AUDITOR
    )

    result = core.read_audit_summary(token)

    assert "data" not in result
    assert "error" in result


@pytest.mark.parametrize("source_type", [
    "missing", "directory", "oversized"
])
def test_invalid_audit_source(tmp_path, source_type):
    path = tmp_path / "audit.jsonl"

    if source_type == "directory":
        path.mkdir()
    elif source_type == "oversized":
        path.write_bytes(b"x" * (MAX_LOG_BYTES + 1))

    core = SecurityCore(audit_file=path)
    token = core.sessions.create(
        "alice", role=Role.AUDITOR
    )

    result = core.read_audit_summary(token)

    assert "data" not in result
    assert "error" in result
    assert str(path) not in str(result)
