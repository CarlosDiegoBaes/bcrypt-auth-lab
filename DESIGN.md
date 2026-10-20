# Design notes (planning — implementation TODO)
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

## Open questions for Diego
1. Flask or FastAPI?
2. Target verify time / cost factor after benchmarking?
3. How to handle >72-byte passwords (reject vs pre-hash, and pre-hash pitfalls)?
4. Add a pepper? Where would it be stored?
5. Migrate to Argon2id eventually, and how?
