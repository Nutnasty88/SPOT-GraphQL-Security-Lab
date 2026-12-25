# SPOT GraphQL Security Lab

Version: 0.2.0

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

- 175 automated tests passed
- 54 SHA-256 file integrity checks passed
- Local HTTP proxy and GraphQL communication verified

## Installation

Requires Python 3.12 or a compatible version.

    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt

## Run Tests

    python -m unittest discover -v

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
- Audit logs are not persistently stored or tamper-resistant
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
