# SimpleBlog — CNS3005 Ethical Hacking, Assignment 1

Private group repository for a University of Technology, Jamaica CNS3005
assignment. Build a small blogging platform, deliberately break it, fix it,
and prove the fixes work.

**Given:** 2026-09-28 · **Due (report + presentation):** 2026-10-23
**Group size:** 4

> ⚠️ **Safety rule, non-negotiable:** `vulnerable/` is intentionally broken
> (SQL injection, stored XSS, CSRF). Run it on `127.0.0.1` only. Never bind it
> to `0.0.0.0` and never expose it through a tunnel (ngrok or similar). Only
> `secured/`, once hardened, may briefly go on a tunnel for the Part 4
> headers scan — see [secured/README.md](secured/README.md).

---

## 1. What this is

SimpleBlog is the scenario the brief hands us: a small blogging platform
(user accounts, posts, comments) that just survived a breach. The
assignment asks for two builds of the same app:

| Build | Folder | Status | Role |
|---|---|---|---|
| Version 1 — intentionally vulnerable | [`vulnerable/`](vulnerable/) | ✅ done, tagged `v1-vulnerable` | Built by the Builder (Role A) |
| Version 2 — secured | [`secured/`](secured/) | 🚧 scaffolded, not yet fixed | Built by the Defender (Role B) |

Both are a Python/Flask + SQLite app, built from a common Jinja template
(adapted from the Edukate HTML template — original preserved untouched under
[`template-original/`](template-original/), its Creative Commons attribution
kept in the app's footer as required by its licence).

Full design rationale and the agent-review plan for Version 2 are in
[`docs/specification.md`](docs/specification.md).

## 2. Assignment scope and marks

| Part | Task | Marks |
|---|---|---|
| 1. Build & Break | Vulnerable app + written explanation of each flaw | 40 |
| 2. Lock It Down | Fix the flaws, document each measure | 20 (+2 bonus) |
| 3. Prove It | Pentest the secured app with Burp Suite, log results | 20 |
| 4. Headers Scorecard | securityheaders.com scan + reflection | +2 bonus |
| 5. Report + Presentation | Written report + 10–15 min presentation | 20 |

## 3. Group plan

| Role | Owns | Name |
|---|---|---|
| A — Builder (lead) | `vulnerable/`: app, DB schema, the planted flaws | *(repo owner)* |
| B — Defender | `secured/`: the four required fixes + one bonus hardening measure | *TBD* |
| C — Attacker | Burp Suite, pentest log, before/after evidence, headers scan | *TBD* |
| D — Documenter/PM | Report, slides, Part 1 write-ups, task board | *TBD* |

Each member runs their **own local copy** — there's nothing to deploy or
share over a network. Clone the repo, follow §5 below, and you have an
identical environment to everyone else's.

### Timeline

| Dates | Milestone |
|---|---|
| Oct 10–11 | Kickoff, roles confirmed, repo set up |
| Oct 12–14 | Build `vulnerable/` |
| Oct 14 | **Checkpoint:** all 3 vulnerability classes must work — ✅ met, tagged `v1-vulnerable` early |
| Oct 15 | C captures "before" evidence against `v1-vulnerable`, before any fixes |
| Oct 15–17 | B hardens `secured/` (see its `SECURITY_TODO.md`) |
| Oct 17–18 | Early headers scan (ngrok, `secured/` only), fix what's missing |
| Oct 18–20 | C pentests `secured/`, builds the results table |
| Oct 20 | **Code freeze** — docs only after this |
| Oct 20–21 | D assembles the report + slides |
| Oct 22 | Rehearsal, proofread, everything final |
| Oct 23 | Present (10–15 min) and submit |

## 4. The six vulnerability entry points (Version 1)

Each of the three required classes has two entry points, for a larger Part 3
pentest surface. All are commented `VULNERABLE (...)` in `vulnerable/app.py`
and its templates, with the exploit mechanism and the intended v2 fix
explained inline.

| # | Class | Location | Mechanism |
|---|---|---|---|
| 1 | SQL injection | `/login` | String-concatenated query; `admin' --` bypasses the password check |
| 2 | SQL injection | `/` search (`?q=`) | Concatenated `LIKE` clause; a crafted `q` closes it and `UNION SELECT`s the `users` table, dumping plaintext passwords |
| 3 | Stored XSS | Post body (`/post/<id>`) | Rendered with Jinja `{{ post.body\|safe }}`, disabling autoescaping |
| 4 | Stored XSS | Comment body (same page) | Same `\|safe` mechanism |
| 5 | CSRF | `/post/<id>/delete` | No token; ownership is still checked, so the attack is tricking the owner into deleting their own post |
| 6 | CSRF | `/account/password` | No token, no current-password field — a bare forged POST takes over the account |

An extra, undocumented-by-the-brief weakness is tracked too: **plaintext
password storage** (`init_db.py`, `app.py`). Fixing it with bcrypt is the
suggested Part 2 bonus measure (+2).

`secured/SECURITY_TODO.md` maps all of the above, plus a hard-coded Flask
session secret found by an automated review, onto the exact fix required for
each — that's Role B's checklist.

## 5. Local setup

Needs Python 3.12+ and git. No database server to install — SQLite is a
single file, created by a script. **Verified to run cleanly on both Windows
and Kali Linux** — see §5.2a for the Linux-specific steps (this matters for
Role C, who will likely run Burp/ZAP and this app from a Kali box).

### 5.1 Clone

```bash
git clone https://github.com/DewyHRite/Ethical-Hacking.git simpleblog
cd simpleblog
```

### 5.2 Create a virtual environment (Windows)

Put the venv somewhere **not** synced by OneDrive (or Dropbox/Google Drive),
to avoid file-lock errors while Flask's reloader or your editor touches
files mid-sync.

```powershell
python -m venv C:\path\outside\onedrive\simpleblog-venv
C:\path\outside\onedrive\simpleblog-venv\Scripts\Activate.ps1
```

If PowerShell blocks the activation script with an execution-policy error,
skip activation and call the venv's `python.exe` directly in every command
below (e.g. `C:\path\...\simpleblog-venv\Scripts\python.exe app.py`).

Then skip to §5.3.

### 5.2a Create a virtual environment (Kali / Debian Linux)

Kali's system Python is "externally managed" (PEP 668) and refuses a plain
`pip install`, and `python3 -m venv` needs one extra package the base image
doesn't ship with. One-time setup on a fresh Kali box:

```bash
sudo apt update && sudo apt install -y python3-venv   # one-time; needs your sudo password
python3 -m venv ~/simpleblog-venv
source ~/simpleblog-venv/bin/activate
```

After `source .../bin/activate`, the plain `python`/`pip` commands below use
the venv automatically — no path prefixing needed, unlike the Windows
instructions. `deactivate` exits the venv when you're done.

This was verified directly against a real Kali Linux install (not just
read through): Python's source parser handled this project's files without
issue, every template and static-asset reference resolves with the exact
case Linux's case-sensitive filesystem requires, and there are no
hard-coded Windows-style paths anywhere in `app.py` or `init_db.py`.

**Full walkthrough with troubleshooting:**
[`docs/linux_setup_guide.md`](docs/linux_setup_guide.md) — the steps above
condensed; that guide has the complete flow (install, init both databases,
run both versions side by side, a quick smoke test) plus fixes for the
errors you're most likely to hit along the way.

### 5.3 Install dependencies

```bash
pip install -r vulnerable/requirements.txt
```

(`secured/requirements.txt` is identical until Role B adds a new pinned
package, e.g. `flask-wtf` for CSRF tokens or `bleach` for sanitisation.)

### 5.4 Initialize the database

```bash
cd vulnerable
python init_db.py      # creates vulnerable/simpleblog.db with seeded test accounts
```

Re-run this any time to reset to a clean state — it deletes and rebuilds the
database file. Seeded accounts (fabricated test data only):

| Username | Password | Role |
|---|---|---|
| `admin` | `admin123` | admin |
| `alice` | `alice123` | user |
| `bob` | `bob123` | user |

### 5.5 Run

```bash
python app.py
```

Open **http://127.0.0.1:5000**. Stop with `Ctrl+C`.

### 5.6 Running `secured/` alongside it

`secured/` is a separate copy with its own database and its own port, so you
can run both at once for before/after comparisons:

```bash
cd ../secured
python init_db.py      # creates secured/simpleblog.db (independent of vulnerable/'s)
python app.py           # http://127.0.0.1:5001
```

See [`secured/README.md`](secured/README.md) and
[`secured/SECURITY_TODO.md`](secured/SECURITY_TODO.md) for what's still
unfixed there and how to fix it.

## 6. Repository layout

```
simpleblog/
  README.md                   this file
  docs/specification.md       full design spec, agent/review plan
  docs/pentest_guide.md       Burp Suite / OWASP ZAP workflow for Part 3
  docs/linux_setup_guide.md   full Kali/Debian setup + troubleshooting
  template-original/          the untouched Edukate template (reference + licence)
  vulnerable/                Version 1 — intentionally vulnerable (tag: v1-vulnerable)
    app.py, init_db.py, requirements.txt
    templates/, static/
  secured/                    Version 2 — hardened build, in progress
    app.py, init_db.py, requirements.txt, SECURITY_TODO.md, README.md
    templates/, static/
```

`*.db`, virtual environments and `.env` files are gitignored — every
member's database is generated locally by `init_db.py`, never committed.

## 7. Git tags

| Tag | Points at | Meaning |
|---|---|---|
| `v1-vulnerable` | Version 1, feature-complete | Frozen snapshot for Part 1 deliverables and C's "before" evidence |
| `v2-secured` | *(not yet created)* | Will mark Version 2 once Role B's checklist is complete, for Part 3's pentest |

## 8. Academic integrity

This is graded group work. All code and written explanations must be the
group's own; AI assistance (used throughout this build) does not substitute
for understanding — every member should be able to explain how each
vulnerability and fix works for the presentation.
