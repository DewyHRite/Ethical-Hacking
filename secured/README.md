# SimpleBlog — Version 2 (secured)

This folder starts as an exact copy of `../vulnerable/` at git tag
`v1-vulnerable`. The three planted flaws and the bonus hardening are now fixed. This is Role B's
(Defender's) patched build for Part 2 of the assignment — see
[`SECURITY_TODO.md`](SECURITY_TODO.md) for the full checklist before
changing anything.

## Run

Use the same virtual environment set up for `vulnerable/` — see the project
root [`README.md`](../README.md) §5.2 (Windows) or §5.2a (Kali/Debian
Linux) if you haven't created one yet. With that venv active:

    python init_db.py
    cd secured
    python app.py      # http://127.0.0.1:5001

(Windows without an activated venv: call the venv's `python.exe` by its full
path instead of plain `python`, as shown in the root README.)

Runs on **port 5001**, not 5000, so you can run this alongside
`vulnerable/app.py` (port 5000) for before/after comparisons without either
one needing to be stopped first. Verified to run on both Windows and Kali
Linux — same checks as `vulnerable/`, see the root README §5.2a.

Same safety rule as v1: **localhost only**. Don't bind to `0.0.0.0`, and
don't put this on ngrok until the headers/CSRF work in `SECURITY_TODO.md` is
at least underway — the point of Part 4's scan is to check headers on a
build you're actively hardening, not the untouched copy.

## Database

This folder's `init_db.py` writes to `secured/simpleblog.db` by default (via
the `SIMPLEBLOG_DB` environment variable, same mechanism as `vulnerable/`),
so it's a separate database from v1's — editing or resetting one never
touches the other.

## Review agents (per `docs/specification.md`)

Megumi (security), Todo (queries), Inumaki (requests/headers), Sukuna
(adversarial challenge on the bonus measure), with Gojo coordinating and
Nobara/Maki/Panda checking template consistency, performance and packaging
once the fixes land. Role B implements; the agents review.

## When finished

Tag the commit `v2-secured` and hand off to Role C for Part 3 (Burp Suite
pentest against this tag).
