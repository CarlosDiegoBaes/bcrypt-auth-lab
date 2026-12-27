# bcrypt auth lab

A small login service that replaces outdated password records with stronger ones **while people sign in**. They notice nothing, and nobody has to reset a password.

![An old hash after its upgrade. Amber dots are the rounds each guess used to cost.](docs/images/upgraded.png)

Each dot is one bcrypt round. Someone guessing passwords from a stolen database has to repeat all of them for every guess.

## Try it

Needs Python 3.12 or newer.

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -e ".[dev]"
LAB_MODE=1 python -m app         # PowerShell: $env:LAB_MODE=1; python -m app
```

Open http://127.0.0.1:8000, create a sample account, then sign in. The sample password is filled in for you.

## What it does

| Problem | What this does |
| --- | --- |
| Old records are weak (unsalted SHA-256, low bcrypt cost) | Rehashes with the current cost after a correct sign-in |
| Two sign-ins, or a password change, at the same moment | Saves an upgrade only if the record has not changed since it was checked |
| Response time reveals which usernames exist | Every failed sign-in does the same amount of bcrypt work, even for unknown names |
| Password guessing | Limits attempts per account and per client before any hashing |
| bcrypt reads only 72 bytes | Refuses longer passwords instead of cutting them short |
| Passwords leaking into logs or errors | Tests search responses, logs and the database for a known password |

## Settings

Set these as environment variables. A `.env` file is not read.

| Name | Default | Meaning |
| --- | --- | --- |
| `BCRYPT_COST` | `12` | 10 to 16. The app will not start if a stored record already uses a higher cost |
| `DATABASE_PATH` | `data/auth.db` | SQLite file |
| `ACCOUNT_ATTEMPTS` | `5` | Failed sign-ins per account in each window |
| `CLIENT_ATTEMPTS` | `30` | Requests per client address in each window |
| `ATTEMPT_WINDOW_SECONDS` | `300` | Length of the window |
| `LAB_MODE` | `0` | `1` allows creating deliberately outdated sample accounts. Never use it on a real service |

## Check it

```bash
ruff check . && ruff format --check . && mypy && pytest && pip-audit --skip-editable
```

GitHub Actions runs the same checks on every push.

## Built with KISS and iced mocha

I built this with Claude Code using two workflows I made. Claude wrote the code. I set the goals, roadmap and scope.

| Workflow | Used for | What it caught |
| --- | --- | --- |
| [KISS](https://github.com/CarlosDiegoBaes/kiss) | Backend | A forged header could dodge the per-client limit, and no test noticed when the unknown-user protection was removed |
| [Iced mocha](https://github.com/CarlosDiegoBaes/iced-mocha) | Interface | Newcomers could not tell what the page was for, and the headline wrongly said passwords get stronger (only the stored hash does) |

- [Diagrams](docs/DIAGRAMS.md): architecture, sign-in sequence, trust boundaries and more
- [Build log](docs/BUILD-LOG.md): each step, what the reviews found, and what was skipped
- [.mocha/](.mocha): the design brief, the quality bar set before building, and the results

The independent design review gave the interface 7.3 out of 10. The target was 9, so that bar was not met.

This is one project, not a comparison. It does not show that these workflows beat plain Claude Code.

## Limits

- It is a lab. There are no sessions, password resets or HTTPS, and it listens only on your own computer.
- Creating an account reveals whether a username is taken. Signing in does not.
- Five wrong guesses lock the real owner out too, until the window passes.
- Attempt counts live in memory. They reset on restart and work only with a single process.
- Behind a proxy, every visitor looks like one client.
- The benchmark, full threat model and Docker image are still to do. See [ROADMAP.md](ROADMAP.md) and [DESIGN.md](DESIGN.md).

Font: Familjen Grotesk, under the SIL Open Font License (see `app/static/fonts`). The bead image was generated with Canva.
