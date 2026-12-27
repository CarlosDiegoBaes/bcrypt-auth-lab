# Build log

How this project was built with two Claude Code workflows I made: [KISS](https://github.com/CarlosDiegoBaes/kiss) for the backend and [iced mocha](https://github.com/CarlosDiegoBaes/iced-mocha) for the interface. Claude wrote the code. I chose the scope and wrote the roadmap and design requirements.

## Part 1: KISS

**Version:** `main` at `1c2c310`

**Routing.** KISS sorts work by risk. Login code is "consequential", so it calls for a written contract first, boundary tests, and an independent review. Primary skill: `build-break-fix`. Finish: `verify-everything`.

### Acceptance contract (written before the code)

| ID | Requirement | How it is checked |
| --- | --- | --- |
| A1 | Same password twice gives different bcrypt hashes at the configured cost | Unit test |
| A2 | Register and login work over HTTP and survive a restart | HTTP test on a file database |
| A3 | Unknown user and wrong password give the same status and body | HTTP test |
| A4 | Failed logins do the same bcrypt work for unknown, current, low-cost and legacy accounts | Count the work, not the clock |
| A5 | Low-cost bcrypt and legacy SHA-256 records are upgraded after a correct login, never after a wrong one | HTTP and store tests |
| A6 | An upgrade never overwrites a newer hash | Stale update and simultaneous login tests |
| A7 | Login attempts are limited per account and per client, before any hashing, and recover later | Tests with a fake clock |
| A8 | Passwords over 72 bytes are refused, never cut short | Boundary tests at 72 and 73 bytes |
| A9 | Passwords never appear in responses, logs or the database file | Search all three for a known password |
| A10 | Unsafe settings stop the app from starting | Config tests |

**Out of scope:** benchmark, full threat model, Docker, sessions or cookies, password reset, Argon2id.

### What happened

1. **Built** the backend and 56 tests against the contract. All passed the first time.
2. **Challenged the tests** by breaking the code on purpose in a copy. Removing the fake check for unknown users broke no test, so A4 was not really proven. Added a test through the real login route.
3. **Independent review** by a fresh agent that did not write the code. No blocking findings. It found the same test gap on its own.

| Finding | Result |
| --- | --- |
| A forged `X-Forwarded-For` header dodged the per-client limit on the same machine | Fixed: `python -m app` ignores proxy headers. Rechecked with 34 forged addresses: 30 allowed, 4 blocked |
| Lowering the cost made older accounts stand out (949 ms against about 240 ms) | Fixed: the app refuses to start |
| No test for two clients, or for hashing while throttled | Fixed: tests added |
| A locked database turned a correct sign-in into an error | Fixed: the upgrade waits |
| An in-memory database setting started, then failed | Fixed: refused at startup |
| An error message revealed the position of an invalid character | Fixed: fixed wording |
| An unknown record format in the database causes an error page | Not fixed: the app never writes one |
| Limits are per process, and lockouts affect the real owner | Documented in the README |

### Contract result

A1 to A10 pass, with 66 tests plus a live run. A4 was also checked by the clock: all four account types failed in 235 to 246 ms in a single live run.

## Part 2: iced mocha

**Version:** `main` at `5831474`, as a light run: every step, one independent reviewer, one improvement round, no design approval stop. I chose those limits to save usage.

| Step | What happened |
| --- | --- |
| `the-order` | Main task: watch an outdated hash get upgraded by an ordinary sign-in |
| `no-par` | Opened three real products in Chrome. None of the screens seen showed what a hash costs, or an upgrade happening |
| `a-big-decision` | Chose one dot per round of work over colour-coded hash text |
| `the-ingredients` | Four images generated with Canva, one used. I asked for this partway through |
| `the-pour` | Built with plain HTML, CSS and JavaScript |
| `taste-test` | First score 6.7. After one round, 7.3. The target was 9, so the visual bar was **not met** |
| `aftertaste` | Written up in `.mocha/AFTERTASTE.md` |

### What it caught

- Newcomers could not tell what the page was for.
- Lighthouse scored 88 because the layout jumped while loading. Now 100.
- The upgrade happened off screen on phones.
- The page called bcrypt cost 10 "cheap to guess", which was unfair.
- The headline said passwords get stronger. Only the stored hash does.

### What was skipped

Three research agents, a second rendered prototype, extra judges, further rounds, a second image generator, professional reference photos and the automatic image gate.

Full evidence: [.mocha/](../.mocha).

## Afterwards: diagrams

The [project diagrams](DIAGRAMS.md) were added a day later, drawn from the finished code. They follow the Project Setter templates on KISS's `experiment/unslop` branch. The build itself used KISS `main`, which does not have them.
