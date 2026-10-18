# Security TODO — Version 2 ("secured" build)

Status: PATCHED (2026-10-17). All items below are implemented in app.py, init_db.py and templates/.
The bcrypt bonus uses werkzeug scrypt hashes. Pre-patch copies are in backups/. Not yet tagged v2-secured.
This checklist maps the assignment's required measures (Part 2, 20 marks + bonus)
onto the code. Each `VULNERABLE (...)` comment from v1 was replaced with a `FIXED (...)`
comment explaining the fix, so the before/after is visible in the diff for the report.

Run `init_db.py` here before testing (`SIMPLEBLOG_DB` defaults to
`secured/simpleblog.db`, separate from `vulnerable/simpleblog.db`).

---

## 1. Prepared statements (parameterised queries)

- [x] `app.py`, `login()` — the query concatenates `username` and `password`
      directly into the SQL string. Replace with
      `"SELECT id, username FROM users WHERE username = ? AND password = ?"`
      and pass `(username, password)` as parameters to `db.execute(...)`.
- [x] `app.py`, `home()` search branch — same problem in the `LIKE` clause.
      Replace the concatenated `'%" + q + "%'` with `LIKE ?` placeholders and
      bind `"%" + q + "%"` as a parameter (the `%` wildcards stay in the
      Python string; only the raw `q` must never be concatenated into SQL).
- [x] Everywhere else already uses parameters (register, post insert/update,
      comment insert, password update) — double-check nothing was missed
      when you edit nearby code.
- **Why this works:** a parameter is sent to SQLite separately from the SQL
  text, so user input can never change the query's structure, no matter what
  characters it contains.
- **Reviewer:** Todo (query review).

## 2. Input sanitisation and output encoding

- [x] `templates/post_detail.html` — remove `|safe` from `{{ post.body|safe }}`
      and `{{ comment.body|safe }}`. Jinja2 autoescapes by default, so simply
      removing the filter is the fix; nothing else needs to change for this
      template to stop executing injected scripts.
- [x] Decide, and document in the report, whether you want to allow *any*
      HTML in posts/comments (e.g. bold/italic via a markdown subset). If
      yes, that needs a sanitising library (e.g. `bleach`) with an allow-list
      of tags — do not hand-roll a strip-tags regex. If no (plain text only,
      recommended for scope), removing `|safe` is sufficient on its own.
- [x] Re-check `register()`'s username validation (`USERNAME_RE`) and the
      post/comment length limits are still reasonable server-side input
      validation — they already exist, just confirm they're not accidentally
      removed while editing.
- **Why this works:** autoescaping converts `<`, `>`, `&`, quotes, etc. into
  HTML entities before they reach the page, so a browser renders them as
  text instead of running them as markup/script.
- **Reviewer:** Megumi (security).

## 3. CSRF tokens for all state-changing requests

- [x] Every `POST` route needs a token: `register`, `login`, `post_new`,
      `post_edit`, `post_delete`, `post_comment`, `account_password`. The
      brief says "all state-changing requests" — treat that literally rather
      than fixing only the two demo targets (`post_delete`,
      `account_password`).
- [x] Implementation options (pick one, document the choice):
      1. **Flask-WTF** (`pip install flask-wtf`) — adds `CSRFProtect(app)`
         plus `{{ csrf_token() }}` in each form. Least code, most common
         choice for a Flask app this size.
      2. **Hand-rolled session token** — store a random token in
         `session['csrf_token']` at login, render it as a hidden field in
         every form, and verify it with `hmac.compare_digest` in a
         `before_request` hook or per-route check before any state change.
- [x] After adding tokens, re-run (or ask the rest of the group to re-run)
      the forged-request tests from `vulnerable/`'s test suite against this
      app — they should now FAIL to apply (expect a 400/403, not a 302).
- **Why this works:** a forged cross-site request can carry the victim's
  session cookie automatically, but it cannot read or guess the per-session
  token, so the server can tell a genuine form submission from a forged one.
- **Reviewer:** Inumaki (request handling).

## 4. Security headers

- [x] Add a `@app.after_request` hook (or `flask-talisman`) that sets, at
      minimum:
      - `Content-Security-Policy` — start from
        `default-src 'self'; img-src 'self' data:` (the template's CSS uses
        small inline `data:` SVGs for form icons) and tighten further if you
        remove any remaining inline script/style (there shouldn't be any —
        confirm with browser devtools).
      - `X-Content-Type-Options: nosniff`
      - `X-Frame-Options: DENY` (or `frame-ancestors 'none'` in the CSP)
      - `Referrer-Policy: strict-origin-when-cross-origin`
      - `Permissions-Policy: geolocation=(), camera=(), microphone=()`
      - `Strict-Transport-Security` only once this runs over HTTPS (e.g.
        behind ngrok for the Part 4 scan) — it has no effect over plain HTTP
        and can be added at scan time.
- [x] Run the Part 4 scorecard scan (securityheaders.com) against this app
      early, over ngrok, to see what's still missing before the deadline.
- **Why this works:** these headers tell the browser to refuse behaviours
  that enable common attacks (inline script execution, MIME-sniffing,
  clickjacking via iframes, leaking the referrer URL) even if a flaw slips
  through the application code.
- **Reviewer:** Inumaki (headers).

## Bonus (+2): pick one hardening measure

- [x] **Recommended: bcrypt password hashing.** Replace the plaintext
      password storage in `init_db.py` and every place `app.py` compares or
      sets a password (`login`, `register`, `account_password`) with
      `werkzeug.security.generate_password_hash` /
      `check_password_hash` (already available via Flask's Werkzeug
      dependency, no new package needed) or the `bcrypt` package directly.
      This is the clearest before/after for the report: dump the database in
      v1, show it's unreadable in v2.
- [x] Alternatives if the group prefers: rate limiting on `/login`
      (e.g. `flask-limiter`), or secure session cookie flags
      (`SESSION_COOKIE_HTTPONLY`, `SESSION_COOKIE_SECURE`,
      `SESSION_COOKIE_SAMESITE='Lax'` or `'Strict'`).
- **Reviewer:** Sukuna (adversarial — will try to break whichever one you pick).

---

## 5. Hard-coded Flask secret key (flagged by automated review, not in the original brief)

- [x] `app.py` — `app.secret_key = "simpleblog-dev-key"`. This key signs the
      session cookie; anyone who reads it (e.g. from this public-ish repo
      history) can forge a valid session for any user. Replace with:
      `app.secret_key = os.environ.get("SECRET_KEY") or os.urandom(32)`
      and set `SECRET_KEY` as an environment variable when running the real
      instance (document this in README.md's run instructions). `os.urandom`
      alone is fine for local dev/demo, since it only needs to be stable for
      the life of one running process — it does not need to survive a
      restart for this assignment's purposes.
- **Reviewer:** Inumaki (session/request handling), alongside item 3.

## When this checklist is done

1. Re-run the full functional test suite (adapt
   `scratchpad/test_step3.py`'s normal-path checks against this app's port).
2. Confirm each vulnerability test from that suite now FAILS to exploit
   (that's the expected, correct outcome here).
3. Tag the commit `v2-secured`.
4. Hand off to C for the Part 3 pentest against this tag.
