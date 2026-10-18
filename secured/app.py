"""SimpleBlog - Version 2 (CNS3005 Assignment 1, "secured" build).

Patched copy of Version 1 (git tag `v1-vulnerable`). Each fix keeps its V1-VUL id
so the before/after is easy to find in the diff and in the report. Pre-patch
files are in secured/backups/.

Fixes applied (see SECURITY_TODO.md for the checklist):
  V1-VUL-01  SQL injection in login      -> parameterised query, lookup by username only
  V1-VUL-04  SQL injection in search     -> parameterised LIKE
  V1-VUL-02a Stored XSS, post body       -> |safe removed in post_detail.html (autoescape)
  V1-VUL-02b Stored XSS, comment body    -> |safe removed in post_detail.html (autoescape)
  V1-VUL-03  CSRF on post deletion       -> per-session CSRF token on every POST
  V1-VUL-05  CSRF on password change     -> CSRF token + current-password check
  Bonus      Plaintext passwords         -> salted scrypt hashes (werkzeug.security)
  Extra      Hard-coded secret key       -> random per-process key unless SECRET_KEY is set
  Extra      Missing security headers    -> CSP, nosniff, frame deny, referrer, permissions
  Extra      Cookie flags, GET logout    -> HttpOnly + SameSite=Lax cookie, logout is POST

Run on localhost only. This copy listens on port 5001 (not 5000) so v1 and v2 can
run side by side for before/after comparisons.
"""
import hmac
import os
import re
import secrets
import sqlite3

from flask import (Flask, abort, flash, g, redirect, render_template, request,
                   session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.environ.get("SIMPLEBLOG_DB", os.path.join(BASE_DIR, "simpleblog.db"))

app = Flask(__name__)

# FIXED (extra): the v1 key was hard-coded, so anyone who read the source could forge a
# session cookie. Now a random key per process (or SECRET_KEY from the environment,
# which keeps sessions valid across restarts). Sessions end when the server restarts.
app.secret_key = os.environ.get("SECRET_KEY") or os.urandom(32)

# FIXED (extra): cookie hardening. HttpOnly stops page scripts reading the session
# cookie; SameSite=Lax stops it being sent on cross-site POSTs (defence in depth
# only: localhost:8000 and localhost:5001 count as the SAME site, so the CSRF token
# below is the real fix). Secure is off because the demo runs over plain HTTP.
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE") == "1",
    MAX_CONTENT_LENGTH=64 * 1024,
)

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,30}$")
MAX_TITLE, MAX_POST, MAX_COMMENT = 200, 10000, 2000

# Verified against when a username does not exist, so a missing user takes about as
# long to reject as a wrong password (avoids a username-enumeration timing signal).
DUMMY_HASH = generate_password_hash("not-a-real-password")


def get_csrf_token():
    """Return this session's CSRF token, creating it on first use."""
    token = session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return token


app.jinja_env.globals["csrf_token"] = get_csrf_token


@app.before_request
def csrf_protect():
    """FIXED (V1-VUL-03, V1-VUL-05): every state-changing request must carry the token
    that was rendered into the form. A forged cross-site request rides the victim's
    cookie but cannot read the token, so it is rejected before any route code runs."""
    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        sent = request.form.get("csrf_token", "") or request.headers.get("X-CSRF-Token", "")
        expected = session.get("csrf_token", "")
        if not expected or not hmac.compare_digest(sent, expected):
            abort(400, description="Invalid or missing CSRF token.")


@app.after_request
def security_headers(resp):
    """FIXED (extra): headers that make the browser refuse common attack behaviours
    even if a flaw slips through. No inline script or style exists in the templates,
    so the CSP can stay strict. img-src data: is for the template's inline SVG icons."""
    resp.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' data:; object-src 'none'; "
        "base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
    )
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    resp.headers["Permissions-Policy"] = "geolocation=(), camera=(), microphone=()"
    resp.headers["Cross-Origin-Opener-Policy"] = "same-origin"
    resp.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    if request.is_secure:
        resp.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    if not request.path.startswith("/static/"):
        resp.headers["Cache-Control"] = "no-store"
    return resp


@app.errorhandler(400)
def bad_request(err):
    return render_template("error.html", page_title="Request rejected", active=None,
                           message=err.description), 400


def get_db():
    """One SQLite connection per request."""
    if "db" not in g:
        if not os.path.exists(DATABASE):
            raise RuntimeError("Database missing. Run:  python init_db.py")
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


@app.route("/")
def home():
    q = request.args.get("q", "").strip()
    db = get_db()
    if q:
        # FIXED (V1-VUL-04, SQL injection): v1 pasted the keyword into the LIKE clause by
        # string concatenation, so a UNION SELECT payload could dump the users table.
        # Now the SQL text is fixed and the keyword is bound as a parameter, so SQLite
        # treats it purely as data whatever characters it contains. The % wildcards live
        # in the Python string, never the user's input.
        query = (
            "SELECT posts.id, posts.title, posts.body, posts.created_at, users.username AS author "
            "FROM posts JOIN users ON users.id = posts.author_id "
            "WHERE posts.title LIKE ? OR posts.body LIKE ? "
            "ORDER BY posts.created_at DESC, posts.id DESC"
        )
        pattern = "%" + q[:100] + "%"
        try:
            rows = db.execute(query, (pattern, pattern)).fetchall()
        except sqlite3.Error:
            flash("Search failed. Please try a different keyword.", "danger")
            rows = []
    else:
        rows = db.execute(
            "SELECT posts.id, posts.title, posts.body, posts.created_at, users.username AS author "
            "FROM posts JOIN users ON users.id = posts.author_id "
            "ORDER BY posts.created_at DESC, posts.id DESC"
        ).fetchall()
    posts = [
        {
            "id": r["id"],
            "title": r["title"],
            "author": r["author"],
            "date": (r["created_at"] or "")[:10],
            "excerpt": (r["body"][:110] + "...") if r["body"] and len(r["body"]) > 110 else (r["body"] or ""),
        }
        for r in rows
    ]
    return render_template("home.html", posts=posts, active="home", search_q=q)


@app.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user_id"):
        return redirect(url_for("home"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")

        if not USERNAME_RE.match(username):
            flash("Username must be 3-30 characters: letters, numbers, underscore.", "danger")
        elif not 6 <= len(password) <= 100:
            flash("Password must be 6-100 characters.", "danger")
        elif password != confirm:
            flash("Passwords do not match.", "danger")
        else:
            db = get_db()
            try:
                # FIXED (bonus): store a salted scrypt hash, never the password itself.
                db.execute("INSERT INTO users (username, password) VALUES (?, ?)",
                           (username, generate_password_hash(password)))
                db.commit()
            except sqlite3.IntegrityError:
                flash("That username is already taken.", "danger")
            else:
                flash("Account created. You can log in now.", "success")
                return redirect(url_for("login"))
    return render_template("register.html", active="register", page_title="Register")


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("home"))
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")

        # FIXED (V1-VUL-01, SQL injection): v1 built the query by concatenation, so
        # admin' -- commented out the password check. Now the username is a bound
        # parameter, and the password is NOT in the SQL at all: the stored hash is
        # fetched and compared in Python with check_password_hash.
        try:
            row = get_db().execute(
                "SELECT id, username, password FROM users WHERE username = ?", (username,)
            ).fetchone()
        except sqlite3.Error:
            flash("Login failed. Please try again.", "danger")
            return render_template("login.html", active="login", page_title="Log in"), 400

        stored = row["password"] if row else DUMMY_HASH
        ok = check_password_hash(stored, password)
        user = row if (row and ok) else None

        if user:
            session.clear()  # new session on login (prevents session fixation)
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            flash("Welcome back, " + user["username"] + ".", "success")
            return redirect(url_for("home"))
        flash("Invalid username or password.", "danger")
    return render_template("login.html", active="login", page_title="Log in")


@app.route("/logout", methods=["POST"])
def logout():
    # FIXED (extra): logout changes state, so it is POST + CSRF token, not a GET link.
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("home"))


@app.route("/post/<int:post_id>")
def post_detail(post_id):
    db = get_db()
    post = db.execute(
        "SELECT posts.id, posts.title, posts.body, posts.author_id, posts.created_at, "
        "posts.updated_at, users.username AS author "
        "FROM posts JOIN users ON users.id = posts.author_id WHERE posts.id = ?",
        (post_id,),
    ).fetchone()
    if post is None:
        flash("Post not found.", "danger")
        return redirect(url_for("home"))
    comments = db.execute(
        "SELECT comments.id, comments.body, comments.created_at, users.username AS author "
        "FROM comments JOIN users ON users.id = comments.author_id "
        "WHERE comments.post_id = ? ORDER BY comments.created_at ASC, comments.id ASC",
        (post_id,),
    ).fetchall()
    return render_template(
        "post_detail.html", post=post, comments=comments, active=None, page_title=post["title"]
    )


@app.route("/post/new", methods=["GET", "POST"])
def post_new():
    if not session.get("user_id"):
        flash("Please log in to create a post.", "danger")
        return redirect(url_for("login"))
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        body = request.form.get("body", "").strip()
        if not title or not body:
            flash("Title and body are required.", "danger")
        elif len(title) > MAX_TITLE or len(body) > MAX_POST:
            flash("Title or body is too long.", "danger")
        else:
            # Parameterised insert. The XSS fix (V1-VUL-02a/b) is on output: the body
            # is stored as typed and escaped when post_detail.html renders it.
            db = get_db()
            db.execute(
                "INSERT INTO posts (author_id, title, body) VALUES (?, ?, ?)",
                (session["user_id"], title, body),
            )
            db.commit()
            flash("Post published.", "success")
            return redirect(url_for("home"))
    return render_template(
        "post_form.html", active="new", page_title="New Post", post=None,
        form_action=url_for("post_new"),
    )


@app.route("/post/<int:post_id>/edit", methods=["GET", "POST"])
def post_edit(post_id):
    if not session.get("user_id"):
        flash("Please log in.", "danger")
        return redirect(url_for("login"))
    db = get_db()
    post = db.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
    if post is None:
        flash("Post not found.", "danger")
        return redirect(url_for("home"))
    # Ordinary ownership check: only the author may edit their own post.
    # This is NOT one of the intentional vulnerabilities for this route.
    if post["author_id"] != session["user_id"]:
        flash("You can only edit your own posts.", "danger")
        return redirect(url_for("post_detail", post_id=post_id))
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        body = request.form.get("body", "").strip()
        if not title or not body:
            flash("Title and body are required.", "danger")
        elif len(title) > MAX_TITLE or len(body) > MAX_POST:
            flash("Title or body is too long.", "danger")
        else:
            db.execute(
                "UPDATE posts SET title = ?, body = ?, updated_at = datetime('now') WHERE id = ?",
                (title, body, post_id),
            )
            db.commit()
            flash("Post updated.", "success")
            return redirect(url_for("post_detail", post_id=post_id))
    return render_template(
        "post_form.html", active=None, page_title="Edit Post", post=post,
        form_action=url_for("post_edit", post_id=post_id),
    )


@app.route("/post/<int:post_id>/delete", methods=["POST"])
def post_delete(post_id):
    if not session.get("user_id"):
        flash("Please log in.", "danger")
        return redirect(url_for("login"))
    db = get_db()
    post = db.execute("SELECT author_id FROM posts WHERE id = ?", (post_id,)).fetchone()
    if post is None:
        flash("Post not found.", "danger")
        return redirect(url_for("home"))
    # FIXED (V1-VUL-03, CSRF): in v1 only the session cookie was needed, so an attacker
    # page could auto-submit a form and delete the logged-in victim's post. The
    # before_request hook now rejects this POST unless it carries the session's CSRF
    # token, which a cross-site page cannot read. The ownership check below remains.
    if post["author_id"] != session["user_id"]:
        flash("You can only delete your own posts.", "danger")
        return redirect(url_for("post_detail", post_id=post_id))
    db.execute("DELETE FROM posts WHERE id = ?", (post_id,))
    db.commit()
    flash("Post deleted.", "success")
    return redirect(url_for("home"))


@app.route("/post/<int:post_id>/comment", methods=["POST"])
def post_comment(post_id):
    if not session.get("user_id"):
        flash("Please log in to comment.", "danger")
        return redirect(url_for("login"))
    db = get_db()
    post = db.execute("SELECT id FROM posts WHERE id = ?", (post_id,)).fetchone()
    if post is None:
        flash("Post not found.", "danger")
        return redirect(url_for("home"))
    body = request.form.get("body", "").strip()
    if not body:
        flash("Comment cannot be empty.", "danger")
        return redirect(url_for("post_detail", post_id=post_id))
    if len(body) > MAX_COMMENT:
        flash("Comment is too long.", "danger")
        return redirect(url_for("post_detail", post_id=post_id))
    # Parameterised insert. Stored as typed; escaped on output (V1-VUL-02b fix).
    db.execute(
        "INSERT INTO comments (post_id, author_id, body) VALUES (?, ?, ?)",
        (post_id, session["user_id"], body),
    )
    db.commit()
    flash("Comment posted.", "success")
    return redirect(url_for("post_detail", post_id=post_id))


@app.route("/account/password", methods=["GET", "POST"])
def account_password():
    if not session.get("user_id"):
        flash("Please log in.", "danger")
        return redirect(url_for("login"))
    if request.method == "POST":
        current = request.form.get("current_password", "")
        new_password = request.form.get("new_password", "")
        confirm = request.form.get("confirm", "")
        db = get_db()
        row = db.execute("SELECT password FROM users WHERE id = ?", (session["user_id"],)).fetchone()
        if row is None or not check_password_hash(row["password"], current):
            flash("Current password is incorrect.", "danger")
        elif not 6 <= len(new_password) <= 100:
            flash("Password must be 6-100 characters.", "danger")
        elif new_password != confirm:
            flash("Passwords do not match.", "danger")
        else:
            # FIXED (V1-VUL-05, CSRF): v1 had no token and no current-password field, so a
            # hidden form on an attacker page could take over the account. Now the CSRF
            # token is enforced (before_request) AND the current password is required,
            # which an attacker never knows. New password is stored as a salted hash.
            db.execute(
                "UPDATE users SET password = ? WHERE id = ?",
                (generate_password_hash(new_password), session["user_id"]),
            )
            db.commit()
            flash("Password updated.", "success")
            return redirect(url_for("home"))
    return render_template("account_password.html", active=None, page_title="Change Password")


if __name__ == "__main__":
    # 127.0.0.1 only. Port 5001 so this can run alongside vulnerable/app.py (port 5000)
    # for before/after comparisons. May be exposed with ngrok for the Part 4 headers
    # scan only (secured app only, never vulnerable/), then shut down.
    app.run(host="127.0.0.1", port=5001, debug=False)
