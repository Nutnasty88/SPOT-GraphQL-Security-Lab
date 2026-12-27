import hashlib

import pytest

from audit_integrity import fingerprint, verify_fingerprint
from audit_reader import MAX_LOG_BYTES


def test_fingerprint_matches_sha256():
    raw = b"audit snapshot"
    assert fingerprint(raw) == hashlib.sha256(raw).hexdigest()


def test_fingerprint_is_deterministic():
    assert fingerprint(b"snapshot") == fingerprint(b"snapshot")


def test_original_snapshot_verifies():
    raw = b"original"
    assert verify_fingerprint(raw, fingerprint(raw))


def test_modified_snapshot_fails():
    assert not verify_fingerprint(
        b"modified", fingerprint(b"original")
    )


def test_empty_snapshot():
    assert verify_fingerprint(b"", fingerprint(b""))


def test_maximum_size_accepted():
    raw = b"x" * MAX_LOG_BYTES
    assert len(fingerprint(raw)) == 64


def test_oversized_data_rejected():
    with pytest.raises(ValueError):
        fingerprint(b"x" * (MAX_LOG_BYTES + 1))


@pytest.mark.parametrize("raw", [
    None, "text", 123, {}, [], bytearray(b"data")
])
def test_invalid_data_type_rejected(raw):
    with pytest.raises(ValueError):
        fingerprint(raw)


@pytest.mark.parametrize("expected", [
    None, 123, "", "a" * 63,
    "a" * 65, "g" * 64, "A" * 64
])
def test_invalid_fingerprint_rejected(expected):
    with pytest.raises(ValueError):
        verify_fingerprint(b"snapshot", expected)


def test_modified_line_ending_detected():
    assert not verify_fingerprint(
        b"record\r\n", fingerprint(b"record\n")
    )


def test_appended_data_detected():
    assert not verify_fingerprint(
        b"record\nextra\n", fingerprint(b"record\n")
    )
