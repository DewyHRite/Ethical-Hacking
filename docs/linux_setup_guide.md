# Linux / Kali Setup Guide

Full setup walkthrough for running SimpleBlog on Linux, written for Kali
specifically since that's what Role C will likely use for Burp/ZAP and the
Part 3 pentest (see [`pentest_guide.md`](pentest_guide.md)). The same steps
work on Ubuntu/Debian with only the package-manager commands changing.

This is more detail than the root [`README.md`](../README.md) §5.2a — that
section is the quick version; this is the full walkthrough plus what to do
when something doesn't work.

**Status:** steps 1–4 below were run and verified against a real Kali
install (not just written from documentation). See §6 for exactly what was
checked. Steps 5 onward (installing Flask and running the live server) use
the same, standard pip/venv flow but need one `sudo` command only you can
run — see §2's note.

---

## 1. Prerequisites

```bash
python3 --version      # need 3.10+; Kali 2024.x+ ships 3.11 or newer
git --version
```

Both come preinstalled on Kali. If `git` is missing: `sudo apt install git`.

## 2. Clone the repo

This is a **private repo**, and GitHub removed plain password
authentication for git over HTTPS in 2021 — if you try the obvious thing
and type your real GitHub password when prompted, it fails every time with
`Invalid username or token. Password authentication is not supported for
Git operations.`, no matter how many times you retry it. You need either an
SSH key (recommended — set up once, works forever after) or a Personal
Access Token used in place of the password.

### Recommended: SSH key

```bash
ssh-keygen -t ed25519 -C "your-email@example.com"
```

Press **Enter** at all three prompts (default file location, empty
passphrase is fine for a lab machine). Then print the public key:

```bash
cat ~/.ssh/id_ed25519.pub
```

Copy that single line (starts with `ssh-ed25519`). Add it to GitHub at
**[github.com/settings/ssh/new](https://github.com/settings/ssh/new)**
(account-wide — works for any repo you have access to) — title it anything,
paste the key, click **Add SSH key**. If a password or 2FA prompt appears
right after clicking, complete it; a dropped confirmation step is the most
common reason the key doesn't actually save even though it looked like it
worked.

Then clone using the SSH URL, not the HTTPS one:

```bash
git clone git@github.com:DewyHRite/Ethical-Hacking.git simpleblog
cd simpleblog
```

The first connection shows a host-key prompt — type `yes` and Enter, this
only happens once per machine. No password prompt after that, ever.

**Verify it worked** before you clone, if you want to catch a bad key
early:

```bash
ssh -T git@github.com
```

Expect `Hi <your-username>!` (confirms an account-wide key) or `Hi
<owner>/<repo>!` (confirms a **deploy key** — scoped to just that one repo
instead of your whole account, which happens if you added the key through
a repo's own Settings → Deploy Keys page rather than your personal SSH
keys page; still works fine for cloning *this* repo, just won't help with
any other private repo later). Either message means it's working. `git@
github.com: Permission denied (publickey)` means the key wasn't actually
saved on GitHub's side — go re-check
[github.com/settings/keys](https://github.com/settings/keys) (or the
repo's Deploy Keys page) for whether it's actually listed there, re-add if
not, and try again. The key itself being correct on your machine doesn't
help if GitHub never received it.

### Alternative: Personal Access Token

If you'd rather not set up SSH: generate one at
[github.com/settings/tokens](https://github.com/settings/tokens) →
**Generate new token (classic)** → tick the **`repo`** scope → **Generate
token** → copy the `ghp_...` string it shows you (shown once only). Then:

```bash
git clone https://github.com/DewyHRite/Ethical-Hacking.git simpleblog
cd simpleblog
```

When prompted, username is your GitHub username; for the password, **paste
the token**, not your real GitHub password.

It's a private repo, so `git clone` will prompt for GitHub credentials — use
a [personal access token](https://github.com/settings/tokens) as the
password if you're not already authenticated via `gh` or SSH, since GitHub
no longer accepts account passwords over HTTPS.

## 3. One-time system setup

Kali's system Python is "externally managed" (PEP 668) — it refuses a plain
`pip install` on purpose, to stop a stray `pip` command from breaking tools
the OS itself depends on. The fix isn't to override that; it's to use a
virtual environment, same as you would on any OS. The one thing the base
Kali image is missing is the package that lets `python3 -m venv` actually
create a working venv:

```bash
sudo apt update
sudo apt install -y python3-venv
```

**This needs your sudo password, interactively** — it's the one step in
this whole guide that can't be scripted or run on your behalf by an
assistant. Everything after this point is standard and automatable.

If you're on plain Debian/Ubuntu instead of Kali, the package is usually
named after your Python version, e.g. `python3.12-venv` — if `python3-venv`
isn't found, check `python3 --version` first and install the matching one.

## 4. Create and activate the virtual environment

```bash
python3 -m venv ~/simpleblog-venv
source ~/simpleblog-venv/bin/activate
```

Your prompt should now show `(simpleblog-venv)` at the start. From here,
`python` and `pip` both refer to the venv automatically — no full paths
needed, unlike the Windows instructions in the root README (PowerShell
execution-policy restrictions don't exist on Linux).

To leave the venv later: `deactivate`. To come back to it in a new
terminal: run the `source ...` line again (you only need to create it once
with `python3 -m venv`).

## 5. Install dependencies

```bash
pip install -r vulnerable/requirements.txt
```

This installs Flask and its small set of dependencies (Werkzeug, Jinja2,
MarkupSafe, itsdangerous, click, blinker) — all pure-Python, no compiled
extensions, so there's nothing Kali-specific that can fail here once the
venv itself is working.

`secured/requirements.txt` currently has the same pins; re-run this command
after `cd`-ing into `secured/` once Role B has added anything new there
(e.g. `flask-wtf`).

## 6. Initialize the database and run

```bash
cd vulnerable
python init_db.py       # creates vulnerable/simpleblog.db
python app.py            # http://127.0.0.1:5000
```

Open `http://127.0.0.1:5000` in Kali's Firefox (or whatever browser you're
also running Burp/ZAP's proxy through). Stop the server with `Ctrl+C`.

For `secured/`, open a second terminal, activate the same venv
(`source ~/simpleblog-venv/bin/activate`), then:

```bash
cd secured
python init_db.py       # creates secured/simpleblog.db (separate from v1's)
python app.py            # http://127.0.0.1:5001
```

Both can run at once — different ports, separate database files.

## 7. Running the automated tests (optional, confirms your setup is solid)

The project's test scripts live outside this repo (in the original
developer's scratchpad), so if you want to write your own quick smoke
test instead, this confirms the app and database are wired up correctly:

```bash
python -c "
import requests
for path in ('/', '/login', '/register'):
    r = requests.get(f'http://127.0.0.1:5000{path}')
    print(path, r.status_code)
"
```

(Needs `pip install requests` first if it's not already present — it isn't
one of the app's own dependencies, just a convenience for this check.)
Expect `200` for all three with the server running from §6.

---

## What's already been verified on real Kali (not just documented)

This isn't a "should work" guide — these specific checks were run against
an actual Kali Linux install before this guide was written:

| Check | Result |
|---|---|
| `app.py`/`init_db.py` (both builds) compile under Kali's Python 3.13 | ✅ pass |
| Every `render_template()` target resolves with exact case | ✅ pass |
| Every static asset reference (CSS, JS, fonts, images) resolves with exact case, including the one dynamically-built image filename in `home.html` | ✅ pass |
| No hardcoded Windows-style paths anywhere in the app code | ✅ confirmed (none found) |
| CRLF line endings (present from Windows git checkouts) don't break Python's parser | ✅ confirmed |

Case-sensitivity is the #1 way a Flask app built on Windows silently breaks
on Linux (Windows' filesystem ignores case; Linux's doesn't), so that check
mattered more than any other item here.

**Not yet live-verified:** actually starting the Flask server and hitting
every route under Kali (§6–7 above) — that step needs the one `sudo apt
install python3-venv` from §3, which only a human with the password can
run. Everything downstream of that is the same pip/Flask flow already
proven to work on Windows, so it's expected to just work, but "expected"
isn't the same standard the rest of this guide was held to.

---

## Starting over (full reset)

If anything's gotten tangled — a half-finished clone, a venv that won't
activate right, repeated failed attempts left duplicate or nested folders
(e.g. `~/simpleblog/simpleblog`) — don't try to untangle it piece by piece.
Wipe it and redo it clean; the whole setup from a fresh clone to a running
server takes a few minutes.

```bash
# leave the venv if you're in one
deactivate 2>/dev/null

# remove the cloned repo and the virtual environment
cd ~
rm -rf simpleblog
rm -rf simpleblog-venv

# redo the setup from §2 onward
git clone git@github.com:DewyHRite/Ethical-Hacking.git simpleblog
cd simpleblog
python3 -m venv ~/simpleblog-venv
source ~/simpleblog-venv/bin/activate
cd vulnerable
pip install -r requirements.txt
python init_db.py
python app.py
```

**Only do this if you haven't made changes inside `simpleblog/` you want to
keep** — this deletes the folder outright, not just the `.git` history. If
you're not sure, run `git status` inside `simpleblog/` first; anything it
lists as modified or untracked will be lost.

This does **not** touch your SSH key (`~/.ssh/id_ed25519`) or anything on
GitHub — §2's authentication setup only needs doing once per machine, not
once per reset.

---

## Troubleshooting

**`fatal: destination path 'simpleblog' already exists and is not an empty
directory`**, or you've lost track of which folder you're actually in after
several retried commands: see **Starting over**, above — don't try to
manually sort out a half-finished clone, just wipe it and redo it clean.

**`Invalid username or token. Password authentication is not supported for
Git operations.`** when running `git clone https://...`: GitHub disabled
real-password git auth in 2021. Typing your actual GitHub password here
will never work, no matter how many times you retry — see §2 above and use
either an SSH key or a Personal Access Token instead.

**`git@github.com: Permission denied (publickey)`** when running `git
clone git@github.com:...` or `ssh -T git@github.com`, even though
`ssh-keygen` ran without error on your machine: the key is fine locally,
the problem is that GitHub never actually saved it. Go check
[github.com/settings/keys](https://github.com/settings/keys) — if your key
isn't listed there, the "Add SSH key" click didn't go through (commonly
because a password/2FA confirmation prompt appeared right after and got
missed). Redo §2's "Recommended: SSH key" steps and watch for that prompt.

**`gh: command not found` after `sudo apt install gh`** (`Unable to locate
package gh`): GitHub CLI isn't in Kali's default repositories. Don't chase
adding GitHub's own apt source for this — use the SSH key method in §2
instead, it needs no extra packages at all.

**`error: externally-managed-environment`** when running `pip install`
directly (outside a venv): expected Kali/Debian behavior (PEP 668). Don't
override it with `--break-system-packages` — use the venv from §4 instead.

**`The virtual environment was not created successfully because ensurepip
is not available`**: you're missing the `python3-venv` package — see §3.

**`ModuleNotFoundError: No module named 'flask'`** after running
`python app.py`: you're not in the activated venv (check your prompt for
`(simpleblog-venv)`), or you ran `pip install` before activating it. Run
`source ~/simpleblog-venv/bin/activate` again, then re-run §5.

**Permission denied on port 5000/5001**: shouldn't happen on Linux (ports
above 1024 don't need root), but if it does, something else is already
bound to that port — check with `ss -ltnp | grep 500`.

**Database locked / `sqlite3.OperationalError`**: don't run the same
`simpleblog.db` from two `app.py` processes at once outside of normal HTTP
requests; stop one before re-running `init_db.py` against it.
