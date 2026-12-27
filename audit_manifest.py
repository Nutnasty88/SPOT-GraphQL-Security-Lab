"""Protected local audit fingerprint manifests."""

import json
import os
import tempfile

from pathlib import Path

from audit_integrity import fingerprint, read_audit_snapshot


def build_manifest(raw):
    """Build a minimal snapshot integrity manifest."""

    digest = fingerprint(raw)

    return {
        "version": 1,
        "algorithm": "sha256",
        "sha256": digest,
        "size_bytes": len(raw)
    }


def export_manifest(file_path, output_path):
    """Export a private manifest without overwriting files."""

    output = Path(output_path)

    if output.suffix.lower() != ".json":
        raise ValueError("Manifest output must be a JSON file")

    raw = read_audit_snapshot(file_path)
    manifest = build_manifest(raw)

    temporary = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=output.parent,
            prefix=".audit-manifest-",
            delete=False
        ) as handle:
            temporary = Path(handle.name)

            json.dump(
                manifest,
                handle,
                indent=2,
                sort_keys=True
            )

            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())

        os.link(temporary, output)

    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)

    return manifest


MAX_MANIFEST_BYTES = 4096

MANIFEST_FIELDS = {
    "version",
    "algorithm",
    "sha256",
    "size_bytes"
}


def validate_manifest(manifest):
    """Validate the exact supported manifest schema."""

    import re
    from audit_reader import MAX_LOG_BYTES

    if not isinstance(manifest, dict):
        raise ValueError("Manifest must be an object")

    if set(manifest) != MANIFEST_FIELDS:
        raise ValueError("Invalid manifest fields")

    if type(manifest["version"]) is not int:
        raise ValueError("Invalid manifest version")

    if manifest["version"] != 1:
        raise ValueError("Unsupported manifest version")

    if manifest["algorithm"] != "sha256":
        raise ValueError("Unsupported manifest algorithm")

    digest = manifest["sha256"]

    if not isinstance(digest, str) or not re.fullmatch(
        r"[0-9a-f]{64}", digest
    ):
        raise ValueError("Invalid manifest fingerprint")

    size = manifest["size_bytes"]

    if type(size) is not int or not 0 <= size <= MAX_LOG_BYTES:
        raise ValueError("Invalid manifest snapshot size")

    return manifest.copy()


def _unique_fields(pairs):
    result = {}

    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate manifest field")

        result[key] = value

    return result


def load_manifest(file_path):
    """Load and validate a bounded local manifest."""

    raw = read_audit_snapshot(file_path)

    if len(raw) > MAX_MANIFEST_BYTES:
        raise ValueError("Manifest exceeds size limit")

    try:
        manifest = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_unique_fields
        )
    except (UnicodeDecodeError, RecursionError) as error:
        raise ValueError("Invalid manifest encoding or structure") from error

    return validate_manifest(manifest)


def verify_snapshot_manifest(raw, manifest_path):
    """Compare snapshot bytes with a trusted manifest."""

    from audit_integrity import verify_fingerprint

    manifest = load_manifest(manifest_path)

    if len(raw) != manifest["size_bytes"]:
        return False

    return verify_fingerprint(
        raw,
        manifest["sha256"]
    )


def verify_manifest(file_path, manifest_path):
    """Compare a local snapshot with a trusted manifest."""

    raw = read_audit_snapshot(file_path)
    return verify_snapshot_manifest(raw, manifest_path)
