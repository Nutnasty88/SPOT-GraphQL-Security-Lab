import argparse
import json
import sys

from audit_reader import summarize_audit_file


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="SPOT Local Defensive Audit Report"
    )

    parser.add_argument(
        "file",
        help="Path to a local JSONL audit file"
    )

    args = parser.parse_args(argv)

    try:
        report = summarize_audit_file(args.file)

        print(json.dumps(report, indent=2))
        return 0

    except (ValueError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
