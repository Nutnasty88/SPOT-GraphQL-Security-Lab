import json

import pytest

import dashboard_export

from audit_dashboard import render_dashboard
from audit_manifest import export_manifest
from audit_summary import summarize_events


@pytest.fixture
def files(tmp_path):
    source = tmp_path / "audit.jsonl"
    manifest = tmp_path / "manifest.json"
    output = tmp_path / "report.html"

    record = {
        "timestamp": "2026-12-27T08:00:00+00:00",
        "event": "profile_access",
        "outcome": "allowed"
    }

    source.write_text(json.dumps(record) + "\n")

    return source, manifest, output


def test_unverified_dashboard_status():
    html = render_dashboard(summarize_events([]))

    assert "NOT VERIFIED - no manifest supplied" in html


def test_verified_dashboard_status():
    html = render_dashboard(
        summarize_events([]),
        integrity_verified=True
    )

    assert "VERIFIED against supplied manifest" in html


@pytest.mark.parametrize("status", [None, "verified", 1])
def test_invalid_dashboard_status(status):
    with pytest.raises(ValueError):
        render_dashboard(
            summarize_events([]),
            integrity_verified=status
        )


def test_verified_export(files):
    source, manifest, output = files
    export_manifest(source, manifest)

    result = dashboard_export.main([
        str(source),
        "--output", str(output),
        "--manifest", str(manifest)
    ])

    assert result == 0
    assert "VERIFIED against supplied manifest" in output.read_text()
    assert output.stat().st_mode & 0o777 == 0o600


def test_unverified_export(files):
    source, manifest, output = files

    result = dashboard_export.main([
        str(source), "--output", str(output)
    ])

    assert result == 0
    assert "NOT VERIFIED - no manifest supplied" in output.read_text()


def test_modified_snapshot_rejects_export(files, capsys):
    source, manifest, output = files
    export_manifest(source, manifest)

    source.write_bytes(
        source.read_bytes().replace(b"allowed", b"denied ")
    )

    result = dashboard_export.main([
        str(source),
        "--output", str(output),
        "--manifest", str(manifest)
    ])

    assert result == 1
    assert not output.exists()
    assert "integrity mismatch" in capsys.readouterr().err


def test_missing_manifest_rejects_export(files):
    source, manifest, output = files

    assert dashboard_export.main([
        str(source),
        "--output", str(output),
        "--manifest", str(manifest)
    ]) == 1

    assert not output.exists()


def test_invalid_manifest_rejects_export(files):
    source, manifest, output = files
    manifest.write_text("invalid manifest")

    assert dashboard_export.main([
        str(source),
        "--output", str(output),
        "--manifest", str(manifest)
    ]) == 1

    assert not output.exists()


def test_verified_export_preserves_existing_output(files):
    source, manifest, output = files
    export_manifest(source, manifest)

    output.write_text("original report")

    assert dashboard_export.main([
        str(source),
        "--output", str(output),
        "--manifest", str(manifest)
    ]) == 1

    assert output.read_text() == "original report"


def test_manifest_metadata_not_disclosed(files):
    source, manifest, output = files
    metadata = export_manifest(source, manifest)

    assert dashboard_export.main([
        str(source),
        "--output", str(output),
        "--manifest", str(manifest)
    ]) == 0

    html = output.read_text()

    assert metadata["sha256"] not in html
    assert str(manifest) not in html
    assert str(source) not in html


def test_verified_bytes_are_same_bytes_summarized(
    files, monkeypatch
):
    source, manifest, output = files
    export_manifest(source, manifest)

    original_reader = dashboard_export.read_audit_snapshot
    original_summary = dashboard_export.summarize_jsonl
    captured = {"reads": 0}

    def tracked_reader(path):
        captured["reads"] += 1
        raw = original_reader(path)
        captured["raw"] = raw

        source.write_bytes(b"changed after snapshot read")

        return raw

    def tracked_summary(raw):
        assert raw is captured["raw"]
        return original_summary(raw)

    monkeypatch.setattr(
        dashboard_export,
        "read_audit_snapshot",
        tracked_reader
    )

    monkeypatch.setattr(
        dashboard_export,
        "summarize_jsonl",
        tracked_summary
    )

    assert dashboard_export.main([
        str(source),
        "--output", str(output),
        "--manifest", str(manifest)
    ]) == 0

    assert captured["reads"] == 1
    assert "VERIFIED against supplied manifest" in output.read_text()
    assert "Allowed: 1 (100.0%)" in output.read_text()
