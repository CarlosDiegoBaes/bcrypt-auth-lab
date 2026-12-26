# Roadmap
- [x] **Phase 0 – Setup:** venv, pyproject, pytest, lint, `.gitignore` (incl. `.env`), GitHub Actions CI for pushes and PRs (lint, tests, dependency vulnerability checks).
- [x] **Phase 1 – Hashing basics:** hash/verify with bcrypt; inspect the `$2b$<cost>$<salt><hash>` format; tests that same password → different hashes.
- [ ] **Phase 2 – Benchmark:** time bcrypt costs 10–14, SHA-256, Argon2id params; pick a cost; publish raw CSV results, hardware/configuration details, median and p95 latency, throughput and labeled comparison charts in docs/.
- [x] **Phase 3 – Auth service:** register/login endpoints, SQLite store, uniform errors, dummy-hash check for unknown users.
- [x] **Phase 4 – Rehash-on-upgrade:** parse cost from stored hash; if below policy (or legacy SHA-256), rehash after successful verify; use conditional database updates; test successful migration, failed login, concurrent logins and stale updates.
- [ ] **Phase 5 – Hardening:** account/client rate limiting with throttling and recovery tests, 72-byte input policy, logging without secrets, timing measurement test, and a threat model with trust boundaries, controls and residual risks. *Done except the full threat model.*
- [ ] **Phase 6 – Reproducible deployment:** Docker image, non-root runtime, runtime configuration, persistent SQLite volume, and documented build/run/test commands. Verify clean checkout setup and CI.
- [ ] **Stretch:** Argon2id migration path; offline guessing-time estimate for own test hashes; concurrent load benchmark.
- [x] **Interface:** sign in, create account, and a visible record upgrade.
