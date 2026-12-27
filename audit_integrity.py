"""Local audit snapshot integrity verification."""

import hashlib
import hmac
import re

from audit_reader import MAX_LOG_BYTES


def fingerprint(raw):
    """Return the SHA-256 fingerprint of bounded audit data."""

    if not isinstance(raw, bytes):
        raise ValueError("Audit data must be bytes")

    if len(raw) > MAX_LOG_BYTES:
        raise ValueError("Audit data exceeds size limit")

    return hashlib.sha256(raw).hexdigest()


def verify_fingerprint(raw, expected):
    """Compare audit data against a trusted fingerprint."""

    if (
        not isinstance(expected, str)
        or not re.fullmatch(r"[0-9a-f]{64}", expected)
    ):
        raise ValueError("Invalid SHA-256 fingerprint")

    return hmac.compare_digest(
        fingerprint(raw),
        expected
    )


def read_audit_snapshot(file_path):
    """Read a bounded regular local audit snapshot."""

    import os
    import stat

    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    fd = os.open(file_path, flags)

    try:
        metadata = os.fstat(fd)

        if not stat.S_ISREG(metadata.st_mode):
            raise ValueError("A regular audit file is required")

        if metadata.st_size > MAX_LOG_BYTES:
            raise ValueError("Audit file exceeds size limit")

        with os.fdopen(fd, "rb", closefd=False) as handle:
            raw = handle.read(MAX_LOG_BYTES + 1)

        if len(raw) > MAX_LOG_BYTES:
            raise ValueError("Audit file exceeds size limit")

        return raw

    finally:
        os.close(fd)


def fingerprint_file(file_path):
    """Fingerprint a local audit snapshot."""

    return fingerprint(read_audit_snapshot(file_path))


def verify_file(file_path, expected):
    """Verify a local snapshot against a trusted fingerprint."""

    return verify_fingerprint(
        read_audit_snapshot(file_path),
        expected
    )
