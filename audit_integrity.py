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
