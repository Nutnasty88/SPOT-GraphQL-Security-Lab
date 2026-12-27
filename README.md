# SPOT GraphQL Security Lab

Version: 0.4.0 (Mad Hatter Edition)

A local, defensive API security education project developed
by Jason Schlagel (Nutnasty88).

## Overview

This project demonstrates how security controls can be
implemented and validated in a Python GraphQL environment
using synthetic accounts and records.

## Security Controls

- Session expiration and revocation
- Cryptographically random session tokens
- Server-side authorization
- Object ownership enforcement
- Public, private and friends-only visibility
- Data integrity and input validation
- Error sanitization
- Automated regression testing
- HTTP bearer-token profile authentication
- End-to-end GraphQL record and mutation authorization
- HTTP request validation and centralized error sanitization
- Bounded GraphQL query resource budgets
- Configurable socket inactivity timeout
- Data-minimized structured security audit events
- Optional SQLite-backed record storage
- Parameterized database operations and constraints
- Verified persistence across independent server processes

## Validation Results

- 338 automated tests passed
- 21 additional subtests passed
- SHA-256 release integrity manifest
- Local HTTP proxy and GraphQL communication verified

## Installation

Requires Python 3.12 or a compatible version.

    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    python -m pip install pytest

## Run Tests

    python -m pytest -q

## Verify Evidence

    sha256sum -c SHA256SUMS.txt

## Run Local GraphQL Server

    python server.py

The default demonstration server listens on 127.0.0.1:8766.

Optional persistent SQLite mode:

    python server.py --port 8767 --database lab.sqlite3

Both modes remain bound to localhost.

## Known Limitations

- Synthetic accounts; sessions and friendship relationships remain in memory
- No production authentication provider
- No database encryption or schema migration framework
- No public session-issuance endpoint
- Broader HTTP protocol validation, total request deadlines and advanced resource accounting remain incomplete
- Audit logs are not automatically persisted or protected against tampering at creation time
- Snapshot verification requires an independently trusted manifest
- Not intended for production deployment

## Responsible Research

This project is intended for defensive education and
authorized research. It contains no third-party proprietary
source code, real customer data or confirmed third-party
vulnerability findings.

## Author

Jason Schlagel
GitHub: https://github.com/Nutnasty88

Related project:
https://github.com/Nutnasty88/NUTTZ-OS

## Mad Hatter Edition

Version 0.3.0 introduces:

- Strict audit record validation.
- Bounded local JSONL ingestion (1 MiB).
- Privacy-preserving audit aggregation.
- Custom Mad Hatter branding.
- Visual outcome analytics.
- Self-contained offline HTML reports.
- Private file permissions and overwrite protection.
- Print-optimized PDF presentation.
- 233 passing automated tests.

Generate a report from an existing local audit file:

    python dashboard_export.py private/audit.jsonl --output private/dashboard.html

Open the report:

    xdg-open private/dashboard.html

Use the browser's Save as PDF function for printable reports.

### Reporting Limitations

- Reports are static snapshots, not live monitoring.
- Record validation does not establish authenticity.
- Exported reports are not encrypted.
- Single-page PDF rendering was verified with synthetic data.
- Private research artifacts are excluded from Git.


## Mad Hatter Edition v0.4.0

This release introduces local SHA-256 audit snapshot
integrity verification.

### New Capabilities

- Bounded SHA-256 snapshot fingerprinting.
- Regular-file validation and final-path symbolic link rejection.
- Private JSON integrity manifests.
- Atomic manifest publication and overwrite protection.
- Strict manifest schema and duplicate field validation.
- Standalone integrity CLI with documented exit codes.
- Optional dashboard verification against a trusted manifest.
- Single-read verification and report aggregation.
- Dashboard export refusal on integrity mismatch.
- 105 additional automated regression tests.

### Create an Integrity Manifest

    python audit_integrity_cli.py create private/audit.jsonl --output private/manifest.json

### Verify an Audit Snapshot

    python audit_integrity_cli.py verify private/audit.jsonl --manifest private/manifest.json

CLI exit codes:

| Code | Meaning |
|---|---|
| 0 | Manifest created or snapshot verified |
| 1 | Snapshot integrity mismatch |
| 2 | Input, argument, manifest or file error |

### Generate a Verified Dashboard

    python dashboard_export.py private/audit.jsonl --manifest private/manifest.json --output private/dashboard.html

When no manifest is supplied, the dashboard explicitly
identifies the snapshot as not verified.

### Validation

- 338 passing automated tests.
- 21 additional passing subtests.
- Zero observed regression failures.
- Synthetic demonstration containing 160 validated records.
- Single-page landscape browser print preview verified.
- Private demonstration artifacts excluded from Git.

### Integrity Limitations

- SHA-256 comparison establishes consistency with a trusted
  manifest, not authenticity or authorship.
- Manifests are unsigned and must be trusted independently.
- Verification applies only to the captured snapshot.
- Reports and manifests are not encrypted.
- File handling targets Linux-compatible environments.
- Atomic manifest publication requires hard-link support.
- This project remains intended for local defensive education,
  not production deployment.
