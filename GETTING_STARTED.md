# SPOT GraphQL Security Lab — Step-by-step guide

**Mad Hatter Edition v0.9.0** · Jason Schlagel (Nutnasty88)

This guide is for the local educational lab on Linux (including Zorin OS and Ubuntu). Use synthetic data only. Keep the service on localhost; this is not a production deployment.

## 1. Check your tools

Open a terminal and run:

```bash
python3 --version
git --version
curl --version
```

Python 3.12 is the version used by the release CI. A working Python virtual environment, Git, curl, and a browser are needed. Install missing tools through your operating system's package manager before continuing.

## 2. Download the lab

```bash
git clone https://github.com/Nutnasty88/SPOT-GraphQL-Security-Lab.git
cd SPOT-GraphQL-Security-Lab
```

This downloads the current default branch, including this guide. For the exact release source and its original manifest, see [v0.5.1](https://github.com/Nutnasty88/SPOT-GraphQL-Security-Lab/releases/tag/v0.5.1).

## 3. Check files and install dependencies

```bash
sha256sum -c SHA256SUMS.txt
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install pytest
python -m pip check
```

Expected: listed files show OK and pip reports no broken requirements. The checksum check compares files with the supplied manifest; independently establish trust in that manifest. Do not ignore a mismatch.

## 4. Run the regression suite

```bash
python -m pytest -q
```

The [recorded v0.9.0 regression evidence](evidence/v0.9.0-regression-tests.txt) reports **557 passed, 69 subtests passed**. Your timing and output may differ; review any failures instead of treating a historical result as today's result.

## 5. Start the local API

In the same terminal:

```bash
python server.py
```

Leave this terminal running. The default address is 127.0.0.1:8766. In a second terminal, check the public health fields:

```bash
curl -sS http://127.0.0.1:8766/graphql \
  -H 'Content-Type: application/json' \
  -d '{"query":"{ health service }"}'
```

Expected JSON (formatting may differ):

```json
{"data":{"health":"ok","service":"SPOT GraphQL Lab"}}
```

This verifies basic local API connectivity, not overall security. The API does not provide a browser GUI or public session issuance endpoint.

### Optional HTTP reception controls

Stop the running server with Ctrl+C before restarting with custom settings:

```bash
python server.py --connection-timeout 3 --request-deadline 10
```

- Connection timeout: socket inactivity limit in seconds.
- Request deadline: absolute request reception limit in seconds.
- Both values must be positive and finite.

These example settings do not impose GraphQL execution or response-writing deadlines.

## Configure the query resolver budget

Stop any running lab server with Ctrl+C before starting
another instance on the same port.

```bash
python server.py --max-resolver-calls 16
```

- Default budget: 32 resolver calls per query.
- Accepted range: 1–32 calls.
- Each query receives an independent budget.
- Budget exhaustion produces sanitized GraphQL errors.
- Mutations are excluded from this budget.
- Mutation requests may contain only one top-level field.
- Repeated, skipped, aliased and metadata root fields count toward this limit.
- Excessive mutation requests are rejected before execution, with a correlated security audit reference.
- Resolver budgets do not limit elapsed execution time,
  CPU usage, memory usage or individual resolver costs.

## 6. Optional: choose persistent SQLite storage

Stop the first server with Ctrl+C, then run in its terminal:

```bash
python server.py --port 8767 --database lab.sqlite3
```

Use port 8767 instead of 8766 in the same local health check. The generated database is local and ignored by Git. Stop the server with Ctrl+C before proceeding.

## 7. Create a synthetic audit snapshot

In the repository with the virtual environment active:

```bash
umask 077
mkdir -p private
demo_dir=$(mktemp -d private/quickstart-XXXXXX)
cat > "$demo_dir/audit.jsonl" <<'JSONL'
{"timestamp":"2026-12-27T00:00:00+00:00","event":"profile_access","outcome":"allowed"}
{"timestamp":"2026-12-27T00:01:00+00:00","event":"record_read","outcome":"denied"}
{"timestamp":"2026-12-27T00:02:00+00:00","event":"visibility_change","outcome":"rejected"}
JSONL
```

These three invented example records contain no account identifiers or actual activity. They are not vulnerability findings. The private directory is excluded from Git.

## 8. Create and verify a manifest

```bash
python audit_integrity_cli.py create "$demo_dir/audit.jsonl" --output "$demo_dir/manifest.json"
python audit_integrity_cli.py verify "$demo_dir/audit.jsonl" --manifest "$demo_dir/manifest.json"
```

A successful verification exits with code 0. Code 1 means a snapshot mismatch; code 2 means an input, manifest, argument, or file error. A matching SHA-256 digest establishes consistency with a trusted manifest, not authenticity.

## 9. Export and view the dashboard

```bash
python dashboard_export.py "$demo_dir/audit.jsonl" \
  --manifest "$demo_dir/manifest.json" \
  --output "$demo_dir/dashboard.html"
xdg-open "$demo_dir/dashboard.html"
```

Expected: **3 validated, 0 invalid, 1 allowed, 1 denied, 1 rejected** and a verified snapshot indicator. The report is a static offline HTML document. If a default browser is not configured, open the HTML file manually.

### What the real dashboard looks like

The images below are cropped screenshots from the earlier v0.4.0 demonstration captured on December 27, 2026. They show a separate synthetic 160-record dataset, not the three-record exercise above.

![Actual dashboard overview showing 160 validated records and zero invalid records](dashboard-overview.png)

![Actual dashboard outcome chart showing 130 allowed, 20 denied and 10 rejected](dashboard-outcomes.png)

Use the browser's Print dialog and select Save as PDF to create a printable copy. Review the preview for page breaks and choose landscape if necessary. Generated reports are not encrypted.

## 10. Cleanly finish and troubleshoot

- Press Ctrl+C in the server terminal to stop any running lab server.
- Run `deactivate` to leave the virtual environment.
- If a port is occupied, stop your previous lab instance or use an unused local port, adjusting the health check accordingly.
- If imports fail, confirm the virtual environment is active and dependencies installed.
- If an output file already exists, start a fresh demo directory. Export and manifest creation protect existing output from overwrite.
- If integrity verification fails, inspect your inputs; do not mark the snapshot verified or bypass verification.
- Keep private logs, manifests, databases and reports out of public commits.

## References

- [Project overview](README.md)
- [Release v0.5.1](https://github.com/Nutnasty88/SPOT-GraphQL-Security-Lab/releases/tag/v0.5.1)
- [Regression evidence](evidence/v0.9.0-regression-tests.txt)
- [CI workflow](.github/workflows/ci.yml)

The release evidence and the historical screenshots are recorded artifacts. This guide's commands were checked against the repository implementation and test expectations; this documentation update does not represent a new executed regression run.
