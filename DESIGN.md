# Design notes
## Architecture
Client → API (register/login) → PasswordService (hash, verify, needs_rehash) → UserStore (SQLite). Benchmark is a separate script.

## Security concepts in play
- **Salt:** bcrypt embeds a random 128-bit salt per hash; defeats rainbow tables and identical-hash leaks.
- **Cost factor:** work = 2^cost; tune to hardware; stored in the hash so it can be raised later.
- **Timing-safe compare:** use the library's verify (constant-time); for unknown users still run a dummy verify to avoid timing-based enumeration.
- **Rehash-on-upgrade:** only possible at login (when plaintext is known); verify → check policy → rehash → save.
- **KDF comparison:** SHA-256 is fast (bad for passwords); bcrypt is CPU-hard; Argon2id is memory-hard and the current OWASP first choice.
- **72-byte limit:** bcrypt truncates input; decide policy.

## Key decisions (proposed)
- Policy lives in config, not code. No secrets in repo.
- Legacy hashes identified by prefix/format.

## Additional design requirements (planned)
- **Rate limiting:** bound login attempts by account and client identity; enforce limits before expensive verification where practical, avoid leaking account existence, and document recovery and abuse cases.
- **Concurrent migration:** use conditional updates against the previously verified credential record; never overwrite a newer hash or a concurrent password change. Test simultaneous successful logins, failed login, and stale updates.
- **Threat model:** document assets, trust boundaries, attacker assumptions, controls and residual risks for online guessing, offline database compromise, enumeration, resource exhaustion and accidental credential exposure. Distinguish lab scope from production guarantees.
- **Reproducibility:** build a Docker image with pinned dependencies and a non-root runtime; inject configuration and secrets at runtime, persist SQLite data outside the container, and document startup and testing.
- **Continuous integration:** GitHub Actions runs lint, pytest and dependency vulnerability checks on pushes and pull requests, including migration and rate-limit regression tests.
- **Benchmark evidence:** record hardware, Python/library versions, KDF parameters, repetitions, median and p95 latency, and throughput. Publish CSV results and labeled charts; separate measured local results from hypothetical attacker estimates. Measure the effect of concurrent requests on latency and resource usage.

## Decisions
1. **FastAPI**, with synchronous routes so bcrypt runs in worker threads.
2. **Cost 12** for now, about 240 ms per check on the build machine. The Phase 2 benchmark should confirm or change it.
3. **Passwords over 72 bytes are refused.** Pre-hashing avoids the limit but adds its own pitfalls, such as null bytes and reused hashes.
4. **New passwords need 15 characters**, following NIST SP 800-63B-4 for sign-in with a password alone.
5. **The cost can only go up.** The app will not start below the highest stored cost, because slower records would stand out by timing.
6. **If saving an upgrade fails, the sign-in still works.** The upgrade is tried again next time.

## Open questions for Diego
1. Add a pepper? Where would it be stored?
2. Migrate to Argon2id eventually, and how?
