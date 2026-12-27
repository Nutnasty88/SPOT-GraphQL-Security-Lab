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


def test_file_fingerprint(tmp_path):
    from audit_integrity import fingerprint_file

    path = tmp_path / "audit.jsonl"
    path.write_bytes(b"local audit snapshot")

    assert fingerprint_file(path) == fingerprint(path.read_bytes())


def test_original_file_verifies(tmp_path):
    from audit_integrity import fingerprint_file, verify_file

    path = tmp_path / "audit.jsonl"
    path.write_bytes(b"original")

    assert verify_file(path, fingerprint_file(path))


def test_modified_file_detected(tmp_path):
    from audit_integrity import fingerprint_file, verify_file

    path = tmp_path / "audit.jsonl"
    path.write_bytes(b"original")
    expected = fingerprint_file(path)

    path.write_bytes(b"modified")

    assert not verify_file(path, expected)


def test_empty_file(tmp_path):
    from audit_integrity import fingerprint_file

    path = tmp_path / "empty.jsonl"
    path.touch()

    assert fingerprint_file(path) == fingerprint(b"")


def test_maximum_file_size(tmp_path):
    from audit_integrity import fingerprint_file

    path = tmp_path / "audit.jsonl"
    path.write_bytes(b"x" * MAX_LOG_BYTES)

    assert len(fingerprint_file(path)) == 64


def test_oversized_file_rejected(tmp_path):
    from audit_integrity import fingerprint_file

    path = tmp_path / "oversized.jsonl"
    path.write_bytes(b"x" * (MAX_LOG_BYTES + 1))

    with pytest.raises(ValueError, match="size limit"):
        fingerprint_file(path)


def test_missing_file_rejected(tmp_path):
    from audit_integrity import fingerprint_file

    with pytest.raises(FileNotFoundError):
        fingerprint_file(tmp_path / "missing.jsonl")


def test_directory_rejected(tmp_path):
    from audit_integrity import fingerprint_file

    with pytest.raises(ValueError, match="regular"):
        fingerprint_file(tmp_path)


def test_symlink_rejected(tmp_path):
    from audit_integrity import fingerprint_file

    target = tmp_path / "audit.jsonl"
    target.write_bytes(b"snapshot")

    link = tmp_path / "link.jsonl"
    link.symlink_to(target)

    with pytest.raises(OSError):
        fingerprint_file(link)


def test_fifo_rejected(tmp_path):
    import os
    from audit_integrity import fingerprint_file

    path = tmp_path / "audit.fifo"
    os.mkfifo(path)

    with pytest.raises(ValueError, match="regular"):
        fingerprint_file(path)


def test_read_preserves_file_contents(tmp_path):
    from audit_integrity import fingerprint_file

    path = tmp_path / "audit.jsonl"
    original = b"unchanged audit data"
    path.write_bytes(original)

    fingerprint_file(path)

    assert path.read_bytes() == original
