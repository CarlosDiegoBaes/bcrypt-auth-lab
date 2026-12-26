# bcrypt-auth-lab (PLANNED — not yet built)

> Status: planning only. No implementation exists yet. Diego will build this himself.

## Overview
A small login/auth service that stores passwords with bcrypt and **transparently rehashes on login** when a stored hash uses an outdated cost factor or algorithm, plus a benchmark/report that justifies the chosen cost factor (bcrypt vs SHA-256 vs Argon2id).

## What it will do (planned)
- Register / login API with bcrypt-hashed passwords (per-hash salt, configurable cost).
- Rehash-on-upgrade: detect old cost / legacy hashes (e.g. unsalted SHA-256 import) and migrate on next successful login.
- Timing-safe verification and uniform responses for unknown users (no user enumeration).
- Benchmark script to pick a cost factor targeting ~250 ms on the deploy hardware, compared with SHA-256 and Argon2id.
- Short write-up: "what an offline attacker gets per guess" at each setting.

## Additional planned deliverables
- Rate limiting for login attempts, with tests for throttling and recovery.
- Concurrent login and hash migration tests to verify that upgrades do not overwrite newer credentials.
- A threat model covering online guessing, stolen password databases, account enumeration, denial of service and credential handling.
- Reproducible Docker deployment with configuration supplied at runtime.
- GitHub Actions CI for linting, automated tests and dependency security checks.
- Benchmark charts and raw results documenting hash/verify latency, throughput, and the security/performance trade-off on identified hardware.

## Why it matters for security
Teaches salting, work factors, the 72-byte bcrypt input limit, timing attacks, user enumeration, password-hash migration, and why fast hashes are wrong for passwords — what OWASP's Password Storage Cheat Sheet expects.

## Tech stack (proposed — Diego decides)
Python 3.12, FastAPI or Flask, `bcrypt` and `argon2-cffi` libs, SQLite, pytest.

## Planned structure
```
app/         # TODO(Diego): API, hashing service, user store
bench/       # TODO(Diego): cost-factor benchmark
tests/       # TODO(Diego)
docs/        # TODO(Diego): results + write-up
```
See ROADMAP.md and DESIGN.md. No secrets are committed; config via env vars (`.env` is git-ignored).
