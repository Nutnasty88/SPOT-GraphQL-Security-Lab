import argparse
import os
import sys

from pathlib import Path
from audit_reader import summarize_audit_file
from audit_dashboard import render_dashboard


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="SPOT Mad Hatter Audit Dashboard"
    )
    parser.add_argument("file", help="Local JSONL audit file")
    parser.add_argument("--output", required=True)

    args = parser.parse_args(argv)

    try:
        output = Path(args.output)

        if output.suffix.lower() != ".html":
            raise ValueError("Output must be an HTML file")

        report = summarize_audit_file(args.file)
        html = render_dashboard(report)

        fd = os.open(
            output,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL,
            0o600
        )

        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(html)

        print(f"Dashboard exported: {output}")
        return 0

    except (ValueError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
