# Project diagrams

The [Project Setter planning set](https://github.com/CarlosDiegoBaes/kiss/tree/experiment/unslop/.claude/skills/unslop/references/diagrams) from KISS, filled in for this project. The blank set is adapted from CSIS 252 class materials at Grossmont College.

**These were drawn after the build**, from the finished code. They describe what exists. They were not the plan it was built from.

## 1. System architecture

```mermaid
flowchart TD
  user([Person with a browser]) <-->|HTTP on 127.0.0.1:8000| ui[Page<br/>app/static]
  ui <-->|JSON| api[Routes and validation<br/>app/api.py]
  config[Settings<br/>app/config.py] -->|checked at startup| api
  api <--> service[Sign-in rules<br/>app/service.py]
  service --> limits[Attempt limits<br/>app/limits.py]
  service --> passwords[Hashing and checking<br/>app/passwords.py]
  service <--> store[Database access<br/>app/store.py]
  store <--> db[(SQLite file)]
```

| Component | Responsibility |
| --- | --- |
| `app/static` | Shows the forms and draws the work per guess |
| `app/api.py` | Checks input, returns uniform errors, sets security headers |
| `app/config.py` | Reads settings and refuses unsafe ones |
| `app/service.py` | Decides the order: limit, look up, check, upgrade |
| `app/limits.py` | Counts attempts per account and per client, in memory |
| `app/passwords.py` | Hashes, checks, and keeps failed sign-ins equally slow |
| `app/store.py` | Saves an upgrade only if the hash has not changed |

There is no external service and no AI in the running app.

## 2. Technical diagrams checklist

| Diagram | Question | Included |
| --- | --- | --- |
| User stories | What are we building and why? | [Yes](#4-user-stories) |
| Use cases | Who uses it and for what? | [Yes](#3-use-cases) |
| Architecture | What are the parts? | [Yes](#1-system-architecture) |
| Sequence | How does an upgrade work? | [Yes](#5-sequence-signing-in-with-an-old-hash) |
| Data flow | Where does the password go? | [Yes](#6-data-flow), without the AI part |
| ER | What is stored? | [Yes](#8-entity-relationship) |
| State | How does a stored hash change? | [Yes](#9-state-a-stored-hash) |
| Flowchart | How is a sign-in decided? | [Yes](#7-flowchart-deciding-a-sign-in) |
| Trust boundaries | What is not trusted? | [Yes](#14-trust-boundaries), added to the set |

## 3. Use cases

```mermaid
flowchart LR
  visitor([Visitor])
  learner([Learner in lab mode])
  operator([Person running it])
  subgraph lab[bcrypt auth lab]
    create[Create account]
    signin[Sign in]
    upgrade[Upgrade an old hash]
    limit[Limit attempts]
    sample[Create a sample with an old hash]
    settings[Choose cost and limits]
  end
  visitor --> create
  visitor --> signin
  learner --> sample
  learner --> signin
  operator --> settings
  signin -.->|includes| limit
  create -.->|includes| limit
  sample -.->|includes| limit
  signin -.->|when the hash is outdated| upgrade
```

**Out of scope:** sessions, password reset, email, HTTPS, an admin page.

## 4. User stories

| ID | Story |
| --- | --- |
| US-01 | As a visitor, I want to create an account so that I can sign in later. |
| US-02 | As a visitor, I want my old password hash upgraded when I sign in so that I never have to reset my password. |
| US-03 | As a visitor, I want to know when I can try again so that a limit does not feel like a broken page. |
| US-04 | As a visitor, I want to be told when my password is too long so that part of it is not silently ignored. |
| US-05 | As the person running it, I want failed sign-ins to look and cost the same so that nobody can find out which usernames exist by signing in. |
| US-06 | As the person running it, I want guessing limited per account and per client so that attacks are slow. |
| US-07 | As the person running it, I want unsafe settings refused at startup so that a typo does not weaken security. |
| US-08 | As a learner, I want to see the work behind each guess so that I understand why bcrypt is slow. |

## 5. Sequence: signing in with an old hash

**Input:** a username and its correct password, stored as SHA-256 or low-cost bcrypt.
**Result:** signed in, with a new bcrypt hash saved.

```mermaid
sequenceDiagram
  actor P as Person
  participant A as Routes
  participant S as Sign-in rules
  participant L as Attempt limits
  participant H as Passwords
  participant D as SQLite
  P->>A: username and password
  A->>A: check format and 72-byte limit
  A->>S: login
  S->>L: reserve client, then account
  alt limit reached
    L-->>S: seconds to wait
    S-->>P: 429 and Retry-After, no hashing done
  else allowed
    S->>D: read stored hash
    S->>H: check password
    alt unknown name or wrong password
      Note over H: same amount of bcrypt work either way
      S-->>P: 401, same message for both
    else correct
      S->>L: clear account count
      S->>H: hash again at today's cost
      S->>D: replace only if the hash is unchanged
      alt saved
        D-->>S: 1 row changed
        S-->>P: 200, upgraded
      else changed meanwhile, or database locked
        D-->>S: not replaced
        S-->>P: 200, not upgraded
      end
    end
  end
```

## 6. Data flow

The template is for AI projects. This app has no AI, so this follows the password instead.

```mermaid
flowchart TD
  typed[/Password typed/] --> check{15 or more characters<br/>and 72 bytes or fewer?}
  check -->|no| refuse[Refused with a reason<br/>password not repeated back]
  check -->|yes| salt[Add a new random salt]
  salt --> hash[bcrypt at today's cost]
  hash --> saved[(Only the hash is saved)]
  typed -.->|never| logs[Logs, errors and database]
```

This shows account creation. Signing in checks only the 72-byte limit, so an old short password still works.

## 7. Flowchart: deciding a sign-in

```mermaid
flowchart TD
  start([Start]) --> valid{Input valid?}
  valid -->|no| r422[422 check the form]
  valid -->|yes| client{Client under limit?}
  client -->|no| r429[429 try later]
  client -->|yes| account{Account under limit?}
  account -->|no| r429
  account -->|yes| exists{Account exists?}
  exists -->|no| burn[Do the same bcrypt work anyway]
  burn --> r401[401 incorrect]
  exists -->|yes| match{Password matches?}
  match -->|no| r401
  match -->|yes| old{Hash outdated?}
  old -->|no| r200[200 signed in]
  old -->|yes| replace[Hash again and try to save]
  replace --> r200
  r422 --> finish([End])
  r429 --> finish
  r401 --> finish
  r200 --> finish
```

## 8. Entity relationship

```mermaid
erDiagram
  USERS {
    text username PK "lowercase, 3 to 32 characters"
    text password_hash "bcrypt, or legacy SHA-256"
  }
```

One table, so there are no relationships to draw. The salt and cost are part of the bcrypt hash. Attempt counts live in memory and are not stored.

## 9. State: a stored hash

```mermaid
stateDiagram-v2
  state "Legacy SHA-256" as legacy
  state "bcrypt below today's cost" as low
  state "bcrypt at today's cost" as current
  [*] --> current: account created
  [*] --> legacy: sample created in lab mode
  [*] --> low: sample created in lab mode
  legacy --> current: correct sign-in
  low --> current: correct sign-in
  current --> low: cost setting raised
```

A wrong password never changes the hash, and neither does signing in when it is already current. If saving an upgrade fails, the hash stays where it was and the next correct sign-in tries again.

## 10. Documentation tree

```text
bcrypt-auth-lab/
├── README.md             what it is and how to run it
├── DESIGN.md             requirements and decisions
├── ROADMAP.md            what is done and what is left
├── docs/
│   ├── DIAGRAMS.md       this file
│   ├── BUILD-LOG.md      how KISS and iced mocha were used
│   └── images/           screenshots
├── .mocha/               design brief, quality bar and results
├── app/
│   ├── api.py            routes
│   ├── service.py        sign-in rules
│   ├── passwords.py      hashing
│   ├── limits.py         attempt limits
│   ├── store.py          database
│   ├── config.py         settings
│   └── static/           the page
├── tests/                backend tests
└── .github/workflows/    automatic checks
```

## 11. Mockup

The finished screens, not a wireframe.

| Desktop | Phone |
| --- | --- |
| ![Desktop view with the form on the left and the dot field on the right](images/demo.png) | ![Phone view with the form on top](images/phone.png) |

## 12. Design-to-code workflow

```mermaid
flowchart TD
  goals[Diego's roadmap<br/>and scope] --> contract[KISS contract<br/>A1 to A10]
  contract --> backend[Claude writes<br/>the backend]
  backend --> tests{Tests and<br/>review pass?}
  tests -->|no| fix[Fix and recheck]
  fix --> tests
  tests -->|yes| brief[Iced mocha<br/>brief and bar]
  brief --> page[Claude builds<br/>the page]
  page --> judge[Independent<br/>review: 6.7]
  judge --> round[One improvement<br/>round: 7.3]
  round --> shipped([Pushed, below<br/>the bar of 9])
```

Details are in the [build log](BUILD-LOG.md).

## 13. Screen notes

![The result after an old hash is upgraded](images/upgraded.png)

| Element | What it does |
| --- | --- |
| Upgrade demo | Opens first in lab mode. Creates a sample account with an old hash |
| Hash choice | Updates the dots before anything is created |
| Dot field | One dot per bcrypt round. Amber is the old work, white is what was added |
| Sign in | Shows a countdown when attempts run out |
| Create account | Counts bytes as you type |

## 14. Trust boundaries

```mermaid
flowchart LR
  subgraph outside[Not trusted]
    browser([Browser])
    header[Forwarded address headers]
  end
  subgraph process[App process]
    gate{Validate input<br/>and limit attempts}
    rules[Sign-in rules]
  end
  subgraph disk[Private disk]
    db[(Password hashes)]
  end
  env[Settings from whoever runs it] -->|refused if unsafe| process
  browser -->|username and password| gate
  header -.->|ignored| gate
  gate -->|allowed attempts only| rules
  gate -->|refused| browser
  rules <-->|hashes only, never passwords| db
```

**Risks that remain**
- Traffic is plain HTTP, so it is only safe on your own computer.
- Anyone who can read the database file can guess passwords offline. bcrypt slows that down but does not stop it.
- Headers are ignored only when started with `python -m app`.
- Lab mode lets anyone who can reach the page create weak sample accounts.

This is a summary. The full threat model is still on the [roadmap](../ROADMAP.md).
