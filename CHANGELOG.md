# SPOT GraphQL Security Lab — Changelog

All notable release changes are documented here.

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
- Remote CI verification pending.

## v0.5.1

- Test infrastructure refactoring.
- Illustrated documentation.
- 431 passing tests and 21 passing subtests.

## Earlier releases

See the GitHub release history and README for historical milestones.
