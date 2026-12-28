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


def test_valid_manifest_schema():
    from audit_manifest import validate_manifest

    manifest = build_manifest(b"snapshot")

    assert validate_manifest(manifest) == manifest


def test_manifest_validation_returns_copy():
    from audit_manifest import validate_manifest

    manifest = build_manifest(b"snapshot")
    assert validate_manifest(manifest) is not manifest


@pytest.mark.parametrize("field,value", [
    ("version", True),
    ("version", "1"),
    ("version", 2),
    ("algorithm", "md5"),
    ("algorithm", None),
    ("sha256", "invalid"),
    ("sha256", "A" * 64),
    ("sha256", "g" * 64),
    ("sha256", None),
    ("size_bytes", True),
    ("size_bytes", -1),
    ("size_bytes", 1048577),
    ("size_bytes", "8"),
    ("size_bytes", 8.0)
])
def test_invalid_manifest_fields(field, value):
    from audit_manifest import validate_manifest

    manifest = build_manifest(b"snapshot")
    manifest[field] = value

    with pytest.raises(ValueError):
        validate_manifest(manifest)


@pytest.mark.parametrize("field", [
    "version", "algorithm", "sha256", "size_bytes"
])
def test_missing_manifest_fields(field):
    from audit_manifest import validate_manifest

    manifest = build_manifest(b"snapshot")
    del manifest[field]

    with pytest.raises(ValueError):
        validate_manifest(manifest)


def test_unexpected_manifest_field():
    from audit_manifest import validate_manifest

    manifest = build_manifest(b"snapshot")
    manifest["extra"] = "unexpected"

    with pytest.raises(ValueError):
        validate_manifest(manifest)


@pytest.mark.parametrize("value", [None, [], "manifest", 123])
def test_non_object_manifest(value):
    from audit_manifest import validate_manifest

    with pytest.raises(ValueError):
        validate_manifest(value)


def test_load_valid_manifest(tmp_path):
    from audit_manifest import load_manifest

    path = tmp_path / "manifest.json"
    expected = build_manifest(b"snapshot")
    path.write_text(json.dumps(expected))

    assert load_manifest(path) == expected


@pytest.mark.parametrize("raw", [
    b"{invalid",
    b"\xff\xfe",
    b'{"version": 1, "version": 2}',
    b"x" * 4097
])
def test_invalid_manifest_file(tmp_path, raw):
    from audit_manifest import load_manifest

    path = tmp_path / "manifest.json"
    path.write_bytes(raw)

    with pytest.raises(ValueError):
        load_manifest(path)


def test_verify_original_manifest(tmp_path):
    from audit_manifest import verify_manifest

    source = tmp_path / "audit.jsonl"
    source.write_bytes(b"original")

    manifest = tmp_path / "manifest.json"
    export_manifest(source, manifest)

    assert verify_manifest(source, manifest)


def test_verify_modified_same_size(tmp_path):
    from audit_manifest import verify_manifest

    source = tmp_path / "audit.jsonl"
    source.write_bytes(b"original")

    manifest = tmp_path / "manifest.json"
    export_manifest(source, manifest)

    source.write_bytes(b"modified")

    assert not verify_manifest(source, manifest)


def test_verify_modified_size(tmp_path):
    from audit_manifest import verify_manifest

    source = tmp_path / "audit.jsonl"
    source.write_bytes(b"original")

    manifest = tmp_path / "manifest.json"
    export_manifest(source, manifest)

    source.write_bytes(b"short")

    assert not verify_manifest(source, manifest)
