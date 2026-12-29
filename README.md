<div align="center">

<img src="assets/spot-mad-hatter.png" alt="SPOT Mad Hatter Edition artwork" width="220">

# SPOT GraphQL Security Lab

### Mad Hatter Edition · v0.9.0

**Defensive API security engineering, built around reproducible evidence.**

Python 3.12 · GraphQL · SQLite · pytest · GitHub Actions

[Release history](https://github.com/Nutnasty88/SPOT-GraphQL-Security-Lab/releases) · [Test evidence](evidence/v0.9.0-regression-tests.txt) · [CI workflow](https://github.com/Nutnasty88/SPOT-GraphQL-Security-Lab/actions) · [Author](https://github.com/Nutnasty88)

| Automated tests | Additional subtests | v0.9.0 CI |
| :---: | :---: | :---: |
| **557 passed** | **69 passed** | [**Successful**](https://github.com/Nutnasty88/SPOT-GraphQL-Security-Lab/actions/runs/52580647594) |

</div>

> **Scope:** A local educational lab using synthetic accounts and records. It is not a production security platform or a claim of third-party vulnerabilities.

## Overview

SPOT is a hands-on demonstration of designing, implementing and validating security controls for a Python GraphQL API. It combines authentication, authorization, input and resource validation, local persistence and privacy-conscious audit reporting into one testable project.

Developed by **Jason Schlagel (Nutnasty88)**.

## What this project demonstrates

| Area | Implemented capabilities |
| --- | --- |
| Identity and sessions | Cryptographically random tokens, hashed storage, expiration, rotation, account-wide revocation, session inventory, configurable session limits and HTTP bearer-token authentication |
| Authorization | Server-side checks, deny-by-default role permissions, record ownership, visibility and mutation authorization |
| Request handling | HTTP request validation, bounded GraphQL resource budgets, configurable socket inactivity timeout, absolute reception deadlines and sanitized errors |
| Data integrity | Input validation, optional SQLite storage, parameterized database operations, constraints and cross-process persistence |
| Audit and reporting | Data-minimized structured security events, validated aggregation, offline dashboards and trusted-manifest snapshot verification |
| Quality assurance | Automated regression tests, recorded evidence, release checksums and continuous integration |

## Architecture at a glance

```mermaid
flowchart TD
    A[Local HTTP client] --> B[HTTP request validation]
    B --> C[GraphQL API]
    C --> D[Security Core]
    D --> E[Session and role policies]
    D --> F[Ownership and visibility policies]
    D --> G[Record repository]
    G --> H[In-memory or SQLite storage]
    D --> I[Structured audit events]
    J[Local audit snapshot] --> K[Integrity verification and aggregation]
    K --> L[Offline HTML report]
```

The report pipeline operates on an existing local audit snapshot; it is not a live monitoring service.

## Latest milestone: v0.9.0 mutation security and audit hardening

- Single top-level mutation field enforced before execution.
- Repeated, aliased and skipped root fields count toward the limit.
- Nested mutation response fields remain supported.
- Rejected requests leave tested in-memory and SQLite records unchanged.
- HTTP and SQLite restart regression validation.
- Dedicated privacy-conscious mutation preflight audit events.
- Correlation between sanitized client errors and audit references.
- Validated audit summary and dashboard compatibility.
- 557 passing automated tests and 69 passing subtests.
- 19 additional automated tests compared with v0.8.0.
- [Recorded regression evidence](evidence/v0.9.0-regression-tests.txt).

Mutation preflight validation is a structural request limit,
not a general transaction rollback or execution-time guarantee.

## Previous milestone: v0.8.0 resolver execution security

- Per-query resolver-call accounting and enforcement.
- Configurable limits from 1 to 32 calls.
- Default budget of 32 resolver calls.
- Independent budgets for each query.
- Sanitized budget exhaustion errors.
- Real loopback HTTP enforcement tests.
- 538 passing automated tests and 69 passing subtests.
- 34 additional automated tests compared with v0.7.0.
- [Recorded regression evidence](evidence/v0.8.0-regression-tests.txt).

Resolver budgets count query resolver calls, not elapsed
execution time, CPU usage, memory usage or I/O costs.
Mutation execution is outside this budget.

## Previous milestone: v0.7.0 HTTP transport security hardening

- Absolute HTTP request reception deadlines.
- Monotonic clock and deadline-aware socket reads.
- Configurable CLI timeout options.
- Positive finite timeout validation.
- Real loopback socket regression testing.
- [20 consecutive successful stability runs](evidence/v0.7.0-deadline-stability.txt), covering 300 deadline test executions.
- 504 passing tests and 31 passing subtests.
- 28 additional tests compared with v0.6.0.
- [GitHub Actions CI run #9 passed](https://github.com/Nutnasty88/SPOT-GraphQL-Security-Lab/actions/runs/52510705217).

## Previous milestone: v0.6.0 session lifecycle security

- Thread-safe session management.
- Explicit expired-session cleanup.
- Atomic token rotation preserving identity, role and expiration.
- Account-wide session revocation.
- Credential-free active-session inventory.
- Optional per-account active-session limits.
- Security Core integration validation.
- 45 additional automated tests compared with v0.5.1.
- 476 passing tests and 21 passing subtests locally.
- [GitHub Actions CI run #8 passed](https://github.com/Nutnasty88/SPOT-GraphQL-Security-Lab/actions/runs/52369454160).

The new lifecycle operations are internal session-manager methods.
Sessions remain in memory, and limits apply per manager instance.
No new public session management endpoints are introduced.

## Previous milestone: v0.5.1 test infrastructure refactor

- Relocated 37 test modules into `tests/`.
- Corrected relative paths in three test modules.
- Added explicit pytest discovery configuration.
- Verified 431 tests and 21 subtests locally.
- No application logic or test assertions changed.
- Remote CI verification remains pending.

## Role-based access control

Mad Hatter v0.5.0 centralizes role permissions with a deny-by-default policy. Trusted roles are associated with authenticated sessions and enforced in the Security Core, GraphQL profile access and audit summary authorization. Record ownership and visibility checks still apply independently.

## Dashboard screenshots

Actual screenshots from the v0.4.0 synthetic 160-record audit demonstration (December 27, 2026). Browser and desktop chrome are excluded.

![Mad Hatter dashboard overview](dashboard-overview.png)

![Audit outcome distribution](dashboard-outcomes.png)

## Getting started

**[Follow the detailed step-by-step setup and dashboard walkthrough →](GETTING_STARTED.md)**

Requires Python 3.12 or a compatible version. All demonstrations are intended for localhost and synthetic data only.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install pytest
```

Run the regression suite:

```bash
python -m pytest -q
```

Start the local GraphQL server:

```bash
python server.py
```

Default address: `127.0.0.1:8766`.

For optional persistent SQLite storage:

```bash
python server.py --port 8767 --database lab.sqlite3
```

Both modes remain bound to localhost.

Configure the query resolver budget:

```bash
python server.py --max-resolver-calls 16
```

- Default resolver budget: 32 calls.
- Accepted range: 1–32 calls.
- The configurable budget applies to GraphQL queries.
- Mutations are excluded from this resolver budget.
- Mutations instead have a single-root-field preflight limit that also counts skipped and metadata fields.
- Resolver budgets do not enforce execution timeouts.


## Evidence and validation

| Recorded checkpoint | Automated tests | Additional subtests |
| --- | ---: | ---: |
| Mad Hatter v0.3.0 | 233 | — |
| [v0.4.0](https://github.com/Nutnasty88/SPOT-GraphQL-Security-Lab/releases/tag/v0.4.0) | 338 | 21 |
| [v0.5.0](https://github.com/Nutnasty88/SPOT-GraphQL-Security-Lab/releases/tag/v0.5.0) | 431 | 21 |
| v0.5.1 | 431 | 21 |
| v0.6.0 | 476 | 21 |
| v0.7.0 | 504 | 31 |
| v0.8.0 | 538 | 69 |
| v0.9.0 | 557 | 69 |

The v0.7.0 regression checkpoint contains 504 automated tests and 31 subtests. See [recorded regression evidence](evidence/v0.7.0-regression-tests.txt).

The v0.6.0 local regression checkpoint contains 476 automated tests and 21 subtests. See [recorded regression evidence](evidence/v0.6.0-regression-tests.txt).

The v0.5.0 release includes 93 additional automated tests compared with v0.4.0, including dedicated audit authorization coverage. Results are recorded checkpoints, not a guarantee of complete security.

- [v0.5.0 regression output](evidence/v0.5.0-regression.txt)
- [v0.4.0 regression output](evidence/v0.4.0-regression-tests.txt)
- [v0.5.0 release CI run](https://github.com/Nutnasty88/SPOT-GraphQL-Security-Lab/actions/runs/52199541641)
- [Additional evidence](evidence/)
- [SHA-256 manifest](SHA256SUMS.txt)

To check the file contents against the current manifest:

```bash
sha256sum -c SHA256SUMS.txt
```

Checksums establish consistency with an independently trusted manifest, not authenticity.

## Release history and reporting

<details>
<summary>Expand detailed Mad Hatter release notes and reporting commands</summary>

### Mad Hatter Edition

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

#### Reporting Limitations

- Reports are static snapshots, not live monitoring.
- Record validation does not establish authenticity.
- Exported reports are not encrypted.
- Single-page PDF rendering was verified with synthetic data.
- Private research artifacts are excluded from Git.


### Mad Hatter Edition v0.4.0

This release introduces local SHA-256 audit snapshot
integrity verification.

#### New Capabilities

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

#### Create an Integrity Manifest

    python audit_integrity_cli.py create private/audit.jsonl --output private/manifest.json

#### Verify an Audit Snapshot

    python audit_integrity_cli.py verify private/audit.jsonl --manifest private/manifest.json

CLI exit codes:

| Code | Meaning |
|---|---|
| 0 | Manifest created or snapshot verified |
| 1 | Snapshot integrity mismatch |
| 2 | Input, argument, manifest or file error |

#### Generate a Verified Dashboard

    python dashboard_export.py private/audit.jsonl --manifest private/manifest.json --output private/dashboard.html

When no manifest is supplied, the dashboard explicitly
identifies the snapshot as not verified.

#### Validation

- 338 passing automated tests.
- 21 additional passing subtests.
- Zero observed regression failures.
- Synthetic demonstration containing 160 validated records.
- Single-page landscape browser print preview verified.
- Private demonstration artifacts excluded from Git.

#### Integrity Limitations

- SHA-256 comparison establishes consistency with a trusted
  manifest, not authenticity or authorship.
- Manifests are unsigned and must be trusted independently.
- Verification applies only to the captured snapshot.
- Reports and manifests are not encrypted.
- File handling targets Linux-compatible environments.
- Atomic manifest publication requires hard-link support.
- This project remains intended for local defensive education,
  not production deployment.


### Mad Hatter Edition v0.5.0

This release introduces centralized role-based access
control (RBAC) for the local defensive API security lab.

#### New Capabilities

- Immutable, deny-by-default role permission policy.
- Trusted roles associated with authenticated sessions.
- Security Core permission enforcement.
- GraphQL profile authorization.
- Auditor-only access to aggregate audit summaries.
- Authorization regression testing.
- Unauthorized audit requests rejected before file ingestion.

#### Permission Matrix

| Permission | Guest | Member | Auditor |
|---|---|---|---|
| Read public information | Allow | Allow | Allow |
| Read profile | Deny | Allow | Allow |
| Read records | Deny | Allow | Deny |
| Update own record | Deny | Allow | Deny |
| Read audit summary | Deny | Deny | Allow |

Unknown roles and permissions are denied by default.
Record ownership and visibility restrictions continue
to apply independently of role permissions.

#### Validation

- 431 passing automated tests.
- 21 additional passing subtests.
- 93 additional tests compared with v0.4.0.
- 11 dedicated audit authorization test cases.
- Zero observed regression failures.
- GitHub Actions regression workflow using Python 3.12
  and pytest.

#### Limitations

- Roles are managed within the local demonstration environment.
- No production identity provider or role administration system.
- Audit summary authorization does not establish log authenticity.
- Passing tests demonstrate covered behavior, not complete security.
- Intended for local defensive education, not production deployment.

</details>

## Known limitations

- Synthetic accounts, in-memory sessions and friendship relationships, and no production identity provider or public session-issuance endpoint.
- No database encryption or schema migration framework.
- Reception deadlines do not limit GraphQL execution or response writing. Broader HTTP validation and resource accounting remain incomplete.
- Audit logs are not automatically persisted or protected from tampering at creation time.
- Reports and manifests are not encrypted; unsigned manifests require independent trust.
- This project is intended for local defensive education, not production deployment.

## Responsible research

This repository contains synthetic data and defensive demonstrations. It contains no third-party proprietary source code, real customer data, or confirmed third-party vulnerability findings. Research involving external systems requires appropriate authorization.

## Author and related work

**Jason Schlagel** · Independent software developer and defensive security researcher

- [GitHub profile](https://github.com/Nutnasty88)
- [Technical portfolio](https://github.com/Nutnasty88/jasonschlagel)
- [NUTTZ-OS](https://github.com/Nutnasty88/NUTTZ-OS)
