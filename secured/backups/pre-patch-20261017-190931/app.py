"""SimpleBlog - Version 2 STARTING POINT (CNS3005 Assignment 1, "secured" build).

THIS FILE IS NOT SECURE YET. It is an exact copy of Version 1 (git tag
`v1-vulnerable`), handed to Role B (Defender) as the starting point for Part 2
("Lock It Down", 20 marks + bonus). Every VULNERABLE comment below is still
live and still exploitable -- fixing them is Role B's work, reviewed by
Megumi (security), Todo (queries), Inumaki (headers/requests) and Sukuna
(adversarial) per docs/specification.md.

See SECURITY_TODO.md in this folder for the full checklist (one item per
vulnerability, tied to the assignment's four required measures) before
changing anything below.

Run on localhost only, same as v1. This copy listens on port 5001 (not 5000)
so v1 and v2 can run side by side locally for before/after comparisons.

Still-open vulnerabilities (fix these, do not just remove the comments):
  V1-VUL-01  SQL injection in the login query              (login)
  V1-VUL-02a Stored XSS in post body                        (post_detail.html render)
  V1-VUL-02b Stored XSS in comment body                      (post_detail.html render)
  V1-VUL-03  CSRF on post deletion                           (post_delete)
  V1-VUL-04  SQL injection in post search                    (home / search)
  V1-VUL-05  CSRF on password change                         (account_password)
Extra weakness documented for the report: plaintext passwords (see init_db.py);
fixing this is the suggested bonus hardening measure (+2, bcrypt).
"""
import os
import re
import sqlite3

from flask import Flask, flash, g, redirect, render_template, request, session, url_for

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.environ.get("SIMPLEBLOG_DB", os.path.join(BASE_DIR, "simpleblog.db"))

app = Flask(__name__)

# Hard-coded demo secret. The secured version reads a random value from the environment.
app.secret_key = "simpleblog-dev-key"

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,30}$")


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
        # VULNERABLE (V1-VUL-04, SQL injection): the search keyword is pasted straight
        # into a LIKE clause by string concatenation instead of a parameter. A payload
        # such as
        #   nonexistentxyz%' UNION SELECT id, username, password, created_at, role FROM users WHERE '1'='1' --
        # closes the first LIKE string early, appends a UNION SELECT that pulls columns
        # out of the users table (matched 1-for-1 against the 5 columns the posts query
        # selects), and uses "--" to comment out the rest of the original statement
        # (the second LIKE clause and the ORDER BY), so the attacker's SELECT is the one
        # that actually returns rows. The result: usernames and plaintext passwords are
        # dumped onto the search-results page. Fixed in v2 with a parameterised LIKE
        # query (`LIKE ?` with `"%" + q + "%"` bound as a parameter, never concatenated).
        query = (
            "SELECT posts.id, posts.title, posts.body, posts.created_at, users.username AS author "
            "FROM posts JOIN users ON users.id = posts.author_id "
            "WHERE posts.title LIKE '%" + q + "%' OR posts.body LIKE '%" + q + "%' "
            "ORDER BY posts.created_at DESC, posts.id DESC"
        )
        try:
            rows = db.execute(query).fetchall()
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
                # Registration uses a parameterised query: only login is meant to be injectable.
                db.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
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

        # VULNERABLE (V1-VUL-01, SQL injection): user input is pasted straight into the SQL
        # string. A username such as   admin' --   ends the string early and comments out the
        # password check. Fixed in v2 with a parameterised query.
        query = ("SELECT id, username FROM users WHERE username = '" + username +
                 "' AND password = '" + password + "'")
        try:
            user = get_db().execute(query).fetchone()
        except sqlite3.Error:
            flash("Login failed. Please try again.", "danger")
            return render_template("login.html", active="login", page_title="Log in"), 400

        if user:
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            flash("Welcome back, " + user["username"] + ".", "success")
            return redirect(url_for("home"))
        flash("Invalid username or password.", "danger")
    return render_template("login.html", active="login", page_title="Log in")


@app.route("/logout")
def logout():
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
        else:
            # Parameterised insert: storage itself is safe. The XSS vectors (V1-VUL-02a/b)
            # live entirely in how post_detail.html RENDERS this body later, not here.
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
    # VULNERABLE (V1-VUL-03, CSRF): this state-changing request requires no CSRF token
    # and no re-authentication -- only a valid session cookie. The one check that does
    # run is ownership (author_id == session user), so a forged cross-site request
    # cannot delete an arbitrary post; what it CAN do is trick an already-logged-in
    # victim into deleting their OWN post, by loading an auto-submitting form that
    # targets this exact URL from an attacker-controlled page (classic CSRF). Fixed in
    # v2 with a per-session CSRF token validated on this route before any DELETE runs.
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
    # Parameterised insert: storage itself is safe (no SQL injection here). The body is
    # saved exactly as submitted, with no HTML sanitisation -- that is intentional, and
    # is what feeds V1-VUL-02b once post_detail.html renders it with |safe.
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
        new_password = request.form.get("new_password", "")
        confirm = request.form.get("confirm", "")
        if not 6 <= len(new_password) <= 100:
            flash("Password must be 6-100 characters.", "danger")
        elif new_password != confirm:
            flash("Passwords do not match.", "danger")
        else:
            # VULNERABLE (V1-VUL-05, CSRF): no CSRF token on this route, and -- by
            # design decision, documented in dev-notes.md -- no CURRENT-password field
            # is requested either. Any POST that rides the victim's session cookie
            # silently changes their password, which is the cleanest possible CSRF demo
            # (a hidden auto-submitting form on an attacker page takes over the account
            # with no information about the old password needed). Fixed in v2 with a
            # CSRF token AND a required current-password confirmation check.
            get_db().execute(
                "UPDATE users SET password = ? WHERE id = ?", (new_password, session["user_id"])
            )
            get_db().commit()
            flash("Password updated.", "success")
            return redirect(url_for("home"))
    return render_template("account_password.html", active=None, page_title="Change Password")


if __name__ == "__main__":
    # 127.0.0.1 only. Port 5001 so this can run alongside vulnerable/app.py (port 5000)
    # for before/after comparisons. Still localhost-only until the fixes below land --
    # do not expose this port with ngrok until SECURITY_TODO.md is complete.
    app.run(host="127.0.0.1", port=5001, debug=False)
