# Roadmap (all phases TODO — Diego implements)
- [ ] **Phase 0 – Setup:** venv, pyproject, pytest, lint, `.gitignore` (incl. `.env`), CI.
- [ ] **Phase 1 – Hashing basics:** hash/verify with bcrypt; inspect the `$2b$<cost>$<salt><hash>` format; tests that same password → different hashes.
- [ ] **Phase 2 – Benchmark:** time bcrypt costs 10–14, SHA-256, Argon2id params; pick a cost; record results in docs/.
- [ ] **Phase 3 – Auth service:** register/login endpoints, SQLite store, uniform errors, dummy-hash check for unknown users.
- [ ] **Phase 4 – Rehash-on-upgrade:** parse cost from stored hash; if below policy (or legacy SHA-256), rehash after successful verify; tests for migration.
- [ ] **Phase 5 – Hardening:** rate limiting, 72-byte input policy, logging without secrets, timing measurement test.
- [ ] **Stretch:** Argon2id migration path; offline cracking-time estimate (own test hashes only, e.g. hashcat benchmark mode); threat-model write-up; Docker.
