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
