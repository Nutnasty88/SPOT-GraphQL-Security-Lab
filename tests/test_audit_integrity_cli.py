import subprocess
import sys

import pytest

from pathlib import Path
from audit_integrity_cli import main


def test_cli_create(tmp_path, capsys):
    source = tmp_path / "audit.jsonl"
    source.write_bytes(b"snapshot")
    manifest = tmp_path / "manifest.json"

    assert main([
        "create", str(source), "--output", str(manifest)
    ]) == 0

    assert manifest.exists()
    assert "Manifest created successfully" in capsys.readouterr().out


def test_cli_verify_original(tmp_path, capsys):
    source = tmp_path / "audit.jsonl"
    source.write_bytes(b"original")
    manifest = tmp_path / "manifest.json"

    main(["create", str(source), "--output", str(manifest)])
    capsys.readouterr()

    assert main([
        "verify", str(source), "--manifest", str(manifest)
    ]) == 0

    assert "Integrity: VERIFIED" in capsys.readouterr().out


def test_cli_verify_modified(tmp_path, capsys):
    source = tmp_path / "audit.jsonl"
    source.write_bytes(b"original")
    manifest = tmp_path / "manifest.json"

    main(["create", str(source), "--output", str(manifest)])
    source.write_bytes(b"modified")

    assert main([
        "verify", str(source), "--manifest", str(manifest)
    ]) == 1

    assert "Integrity: MISMATCH" in capsys.readouterr().err


def test_cli_missing_source(tmp_path, capsys):
    assert main([
        "create",
        str(tmp_path / "missing.jsonl"),
        "--output",
        str(tmp_path / "manifest.json")
    ]) == 2

    assert "Error:" in capsys.readouterr().err


def test_cli_invalid_manifest(tmp_path, capsys):
    source = tmp_path / "audit.jsonl"
    source.write_bytes(b"snapshot")

    manifest = tmp_path / "manifest.json"
    manifest.write_text("invalid manifest")

    assert main([
        "verify", str(source), "--manifest", str(manifest)
    ]) == 2

    assert "Error:" in capsys.readouterr().err


def test_cli_overwrite_protection(tmp_path):
    source = tmp_path / "audit.jsonl"
    source.write_bytes(b"snapshot")

    manifest = tmp_path / "manifest.json"
    manifest.write_bytes(b"existing")

    assert main([
        "create", str(source), "--output", str(manifest)
    ]) == 2

    assert manifest.read_bytes() == b"existing"


@pytest.mark.parametrize("arguments", [
    [],
    ["unknown"],
    ["create"],
    ["verify"],
    ["create", "audit.jsonl"],
    ["verify", "audit.jsonl"]
])
def test_cli_argument_errors(arguments):
    with pytest.raises(SystemExit) as error:
        main(arguments)

    assert error.value.code == 2


def test_cli_help():
    with pytest.raises(SystemExit) as error:
        main(["--help"])

    assert error.value.code == 0


def test_cli_subprocess_exit_codes(tmp_path):
    script = Path(__file__).resolve().parent.parent.joinpath("audit_integrity_cli.py")

    source = tmp_path / "audit.jsonl"
    source.write_bytes(b"original")

    manifest = tmp_path / "manifest.json"

    def run(*args):
        return subprocess.run(
            [sys.executable, str(script), *args],
            capture_output=True,
            text=True,
            timeout=10
        )

    created = run(
        "create", str(source), "--output", str(manifest)
    )
    assert created.returncode == 0

    verified = run(
        "verify", str(source), "--manifest", str(manifest)
    )
    assert verified.returncode == 0

    source.write_bytes(b"modified")

    mismatch = run(
        "verify", str(source), "--manifest", str(manifest)
    )
    assert mismatch.returncode == 1

    invalid = run(
        "verify", str(source),
        "--manifest", str(tmp_path / "missing.json")
    )
    assert invalid.returncode == 2
