"""SPOT Mad Hatter local audit integrity CLI."""

import argparse
import sys

from audit_manifest import export_manifest, verify_manifest


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="SPOT Mad Hatter Audit Integrity"
    )

    commands = parser.add_subparsers(
        dest="command",
        required=True
    )

    create = commands.add_parser(
        "create",
        help="Create a protected snapshot manifest"
    )

    create.add_argument("file", help="Local audit snapshot")
    create.add_argument("--output", required=True)

    verify = commands.add_parser(
        "verify",
        help="Verify against a trusted manifest"
    )

    verify.add_argument("file", help="Local audit snapshot")
    verify.add_argument("--manifest", required=True)

    args = parser.parse_args(argv)

    try:
        if args.command == "create":
            manifest = export_manifest(args.file, args.output)

            print("Manifest created successfully")
            print(f"Algorithm: {manifest['algorithm']}")
            print(f"SHA-256: {manifest['sha256']}")
            print(f"Size: {manifest['size_bytes']} bytes")

            return 0

        if args.command == "verify":
            if verify_manifest(args.file, args.manifest):
                print("Integrity: VERIFIED")
                return 0

            print("Integrity: MISMATCH", file=sys.stderr)
            return 1

    except (ValueError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2

    return 2


if __name__ == "__main__":
    sys.exit(main())
