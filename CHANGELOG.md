# SPOT GraphQL Security Lab — Changelog

All notable release changes are documented here.

## v0.9.0 — Mad Hatter Mutation Security and Audit Hardening

### Added

- Single-root mutation preflight validation.
- Structural counting of repeated, aliased and skipped root fields.
- Rejection before mutation resolver execution.
- In-memory, HTTP and persistent SQLite regression coverage.
- Persistent record verification after HTTP server restart.
- Dedicated mutation preflight rejection audit event.
- Sanitized client-error and audit-reference correlation.
- Audit summary and dashboard compatibility.

### Validation

- 557 passing automated tests.
- 69 passing subtests.
- 19 additional automated tests compared with v0.8.0.
- [Release preparation CI run #13 passed](https://github.com/Nutnasty88/SPOT-GraphQL-Security-Lab/actions/runs/52580647594).

### Known limitations

- The single-root policy counts metadata and skipped fields.
- Query resolver-call budgets remain query-only.
- General transaction rollback is not implemented.
- Execution time, CPU, memory and individual resolver costs are not bounded.
- Audit records are not tamper-resistant at creation time.
- Intended for localhost defensive education.

## v0.8.0 — Mad Hatter Resolver Execution Security

### Added

- Per-query resolver execution budgets.
- Configurable limits from 1 to 32 resolver calls.
- Independent budgets for each query.
- CLI configuration and HTTP enforcement.
- Strict configuration validation.
- Sanitized budget exhaustion errors.

### Validation

- 538 passing automated tests.
- 69 passing subtests.
- 34 additional tests compared with v0.7.0.
- [Release preparation CI run #11 passed](https://github.com/Nutnasty88/SPOT-GraphQL-Security-Lab/actions/runs/52574820420).

### Known limitations

- Query resolver limits do not cover mutations.
- Execution time and individual resolver costs are not bounded.
- Intended for local defensive education.

## v0.7.0 — Mad Hatter HTTP Transport Security

### Added

- Absolute HTTP request reception deadlines.
- Monotonic clock and deadline-aware socket reads.
- Configurable HTTP timeout and deadline CLI options.
- Positive finite timeout validation.
- Real loopback socket regression tests.

### Validation

- 504 passing automated tests.
- 31 passing subtests.
- 28 additional tests compared with v0.6.0.
- Zero observed regression failures in local validation.
- [GitHub Actions CI run #9 passed](https://github.com/Nutnasty88/SPOT-GraphQL-Security-Lab/actions/runs/52510705217).

### Known limitations

- Reception deadlines do not limit GraphQL execution.
- Reception deadlines do not limit response writing.
- Intended for local defensive education, not production deployment.

## v0.6.0 — Mad Hatter Session Lifecycle Security

### Added

- Thread-safe session manager operations using a reentrant lock.
- Explicit expired-session cleanup.
- Atomic session token rotation.
- Account-wide session revocation.
- Privacy-preserving active-session inventory.
- Optional per-account active-session limits.
- Session lifecycle integration tests with the Security Core.

### Security design

- Rotation preserves identity, role and original expiration.
- Revoked and expired tokens cannot be rotated.
- Session inventory excludes raw tokens and token digests.
- Session limits preserve existing sessions.
- Account-wide revocation preserves other accounts' sessions.

### Validation

- 476 passing automated tests.
- 21 passing subtests.
- 69 passing session tests.
- 45 additional tests compared with v0.5.1.
- Zero observed regression failures in local validation.

### Known limitations

- Session storage remains in memory.
- Session limits apply per session-manager instance.
- New lifecycle methods are internal, not public API endpoints.
- Expiration cleanup is explicit.
- Revocation does not cancel previously authorized in-flight requests.
- Intended for local defensive education, not production deployment.
- GitHub Actions CI run #8 completed successfully.

## v0.5.1

- Test infrastructure refactoring.
- Illustrated documentation.
- 431 passing tests and 21 passing subtests.

## Earlier releases

See the GitHub release history and README for historical milestones.
