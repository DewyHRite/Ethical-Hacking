"""Create (or reset) the SimpleBlog SQLite database with fabricated demo data.

Usage:  python init_db.py [path-to-db]

Running it again DELETES the existing database file and rebuilds it, which is the
repeatable reset used before every demonstration and test run.

All accounts and content below are fabricated test data for the local lab.
FIXED (Part 2 bonus): passwords are stored as salted scrypt hashes
(werkzeug.security), not plaintext as in Version 1. The demo passwords below are
unchanged so testers can still log in; only their stored form differs.
"""
import os
import sqlite3
import sys

from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB = os.environ.get("SIMPLEBLOG_DB", os.path.join(BASE_DIR, "simpleblog.db"))

SCHEMA = """
CREATE TABLE users (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    username   TEXT NOT NULL UNIQUE,
    password   TEXT NOT NULL,
    role       TEXT NOT NULL DEFAULT 'user',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE posts (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    author_id  INTEGER NOT NULL REFERENCES users(id),
    title      TEXT NOT NULL,
    body       TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE comments (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id    INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    author_id  INTEGER NOT NULL REFERENCES users(id),
    body       TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""

# (username, password, role)
USERS = [
    ("admin", "admin123", "admin"),
    ("alice", "alice123", "user"),
    ("bob", "bob123", "user"),
]

# (author username, title, body)
POSTS = [
    ("admin", "Welcome to SimpleBlog",
     "SimpleBlog is a small place to share ideas.\n\nCreate an account, write a post, "
     "and join the conversation in the comments."),
    ("alice", "Writing your first post",
     "Log in, click New Post, and give your post a title and some text. You can come "
     "back and edit it whenever you like."),
    ("bob", "Join the conversation",
     "Comments are open on every post. Be kind, be curious, and say hello."),
]

# (post title, author username, body)
COMMENTS = [
    ("Welcome to SimpleBlog", "alice", "Great to be here!"),
    ("Welcome to SimpleBlog", "bob", "Looking forward to reading more."),
    ("Writing your first post", "bob", "Thanks, this was helpful."),
]


def build(path=DEFAULT_DB):
    if os.path.exists(path):
        os.remove(path)
    conn = sqlite3.connect(path)
    try:
        conn.executescript(SCHEMA)
        conn.executemany(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            [(u, generate_password_hash(pw), role) for u, pw, role in USERS],
        )
        ids = {u: i for i, u in conn.execute("SELECT id, username FROM users")}
        for author, title, body in POSTS:
            conn.execute("INSERT INTO posts (author_id, title, body) VALUES (?, ?, ?)",
                         (ids[author], title, body))
        post_ids = {t: i for i, t in conn.execute("SELECT id, title FROM posts")}
        for title, author, body in COMMENTS:
            conn.execute("INSERT INTO comments (post_id, author_id, body) VALUES (?, ?, ?)",
                         (post_ids[title], ids[author], body))
        conn.commit()
    finally:
        conn.close()
    return path


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_DB
    print("Database created:", build(target))
