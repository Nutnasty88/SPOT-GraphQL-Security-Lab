import json
import stat

import pytest

from audit_integrity import fingerprint
from audit_manifest import build_manifest, export_manifest


def test_manifest_structure():
    raw = b"synthetic snapshot"

    assert build_manifest(raw) == {
        "version": 1,
        "algorithm": "sha256",
        "sha256": fingerprint(raw),
        "size_bytes": len(raw)
    }


def test_empty_snapshot_manifest():
    manifest = build_manifest(b"")
    assert manifest["size_bytes"] == 0
    assert manifest["sha256"] == fingerprint(b"")


def test_manifest_export(tmp_path):
    source = tmp_path / "audit.jsonl"
    source.write_bytes(b"snapshot")

    output = tmp_path / "manifest.json"
    result = export_manifest(source, output)

    assert json.loads(output.read_text()) == result


def test_manifest_private_permissions(tmp_path):
    source = tmp_path / "audit.jsonl"
    source.write_bytes(b"snapshot")

    output = tmp_path / "manifest.json"
    export_manifest(source, output)

    assert stat.S_IMODE(output.stat().st_mode) == 0o600


def test_manifest_overwrite_rejected(tmp_path):
    source = tmp_path / "audit.jsonl"
    source.write_bytes(b"snapshot")

    output = tmp_path / "manifest.json"
    output.write_bytes(b"existing manifest")

    with pytest.raises(FileExistsError):
        export_manifest(source, output)

    assert output.read_bytes() == b"existing manifest"


def test_manifest_invalid_extension(tmp_path):
    source = tmp_path / "audit.jsonl"
    source.write_bytes(b"snapshot")

    output = tmp_path / "manifest.txt"

    with pytest.raises(ValueError, match="JSON"):
        export_manifest(source, output)

    assert not output.exists()


def test_manifest_excludes_raw_data(tmp_path):
    source = tmp_path / "audit.jsonl"
    source.write_bytes(b"private synthetic contents")

    output = tmp_path / "manifest.json"
    export_manifest(source, output)

    contents = output.read_text()

    assert "private synthetic contents" not in contents
    assert str(source) not in contents


def test_manifest_preserves_source(tmp_path):
    source = tmp_path / "audit.jsonl"
    original = b"unchanged snapshot"

    source.write_bytes(original)

    export_manifest(source, tmp_path / "manifest.json")

    assert source.read_bytes() == original


def test_manifest_rejects_destination_symlink(tmp_path):
    source = tmp_path / "audit.jsonl"
    source.write_bytes(b"snapshot")

    target = tmp_path / "existing.json"
    target.write_bytes(b"protected contents")

    output = tmp_path / "manifest.json"
    output.symlink_to(target)

    with pytest.raises(FileExistsError):
        export_manifest(source, output)

    assert target.read_bytes() == b"protected contents"


def test_manifest_temporary_cleanup_success(tmp_path):
    source = tmp_path / "audit.jsonl"
    source.write_bytes(b"snapshot")

    export_manifest(source, tmp_path / "manifest.json")

    assert not list(tmp_path.glob(".audit-manifest-*"))


def test_manifest_temporary_cleanup_failure(tmp_path):
    source = tmp_path / "audit.jsonl"
    source.write_bytes(b"snapshot")

    output = tmp_path / "manifest.json"
    output.touch()

    with pytest.raises(FileExistsError):
        export_manifest(source, output)

    assert not list(tmp_path.glob(".audit-manifest-*"))


def test_missing_source_creates_no_manifest(tmp_path):
    output = tmp_path / "manifest.json"

    with pytest.raises(FileNotFoundError):
        export_manifest(tmp_path / "missing.jsonl", output)

    assert not output.exists()
