"""Create (or reset) the SimpleBlog SQLite database with fabricated demo data.

Usage:  python init_db.py [path-to-db]

Running it again DELETES the existing database file and rebuilds it, which is the
repeatable reset used before every demonstration and test run.

All accounts and content below are fabricated test data for the local lab.
INTENTIONAL WEAKNESS: passwords are stored in plaintext (Version 1 only). The
secured version replaces this with bcrypt hashing (Part 2 bonus measure).
"""
import os
import sqlite3
import sys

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
# NOTE: admin/alice/bob are the original three accounts and must keep their exact
# usernames/passwords/roles - other code and the scratchpad test suite reference
# them directly. morgan/priya/jamal/sofia/liam/nadia are fabricated additions used
# only to give the demo more realistic volume (varied authors for posts/comments).
USERS = [
    ("admin", "admin123", "admin"),
    ("alice", "alice123", "user"),
    ("bob", "bob123", "user"),
    ("morgan", "morgan123", "user"),
    ("priya", "priya123", "user"),
    ("jamal", "jamal123", "user"),
    ("sofia", "sofia123", "user"),
    ("liam", "liam123", "user"),
    ("nadia", "nadia123", "user"),
]

# (author username, title, body)
# The first three posts are the original seed content and are kept byte-for-byte
# the same (a scratchpad test searches for "Writing your first post" by title).
# The remaining ten are fabricated, benign, multi-paragraph blog posts added for
# volume: ordinary opinions/how-tos across tech, cooking, travel, study tips,
# fitness, photography, and similar everyday topics - no exploit payloads.
POSTS = [
    ("admin", "Welcome to SimpleBlog",
     "SimpleBlog is a small place to share ideas.\n\nCreate an account, write a post, "
     "and join the conversation in the comments."),
    ("alice", "Writing your first post",
     "Log in, click New Post, and give your post a title and some text. You can come "
     "back and edit it whenever you like."),
    ("bob", "Join the conversation",
     "Comments are open on every post. Be kind, be curious, and say hello."),
    ("morgan", "Five Browser Extensions That Actually Save Time",
     "I used to install every extension that promised to make my browser faster, and "
     "most of them just added clutter. After a few rounds of uninstalling, here are "
     "the five I still use every day: an ad blocker, a tab manager that groups "
     "related tabs automatically, a password manager, a reading mode that strips "
     "distracting layouts, and a simple screenshot tool with built in annotation.\n\n"
     "The tab manager made the biggest difference for me. I used to keep forty tabs "
     "open because I was afraid of losing something, and that habit slowed "
     "everything down. Grouping tabs by project means I can close a whole research "
     "session in one click and trust that I can get it back later if I need it."),
    ("priya", "A Lazy Sunday Curry That Never Fails",
     "Sunday curry is my reset button. I start with onions cooked low and slow "
     "until they turn a deep golden color, then add garlic, ginger, and whatever "
     "vegetables are about to go bad in the fridge. The trick nobody tells you is "
     "that the curry tastes better the longer the spices sit in the oil before the "
     "liquid goes in.\n\nI usually make double the amount because it freezes well "
     "and tastes even better the next day once the flavors have had time to settle. "
     "If you only remember one thing from this post, let it be patience with the "
     "onions. Rushing that step is the most common reason a curry turns out flat."),
    ("jamal", "Three Days in Kingston: What I'd Do Differently",
     "I planned my Kingston trip around museums and ended up spending most of my "
     "time stuck in traffic between them. Next time I would pick two "
     "neighborhoods, settle into each for a full day, and leave the rest of the "
     "list for a future visit. Trying to see everything meant I barely got to talk "
     "to anyone.\n\nThe best afternoon of the whole trip was an unplanned one. I "
     "got lost looking for a bakery, ended up at a tiny food stall instead, and "
     "spent an hour talking with the owner about how the area had changed over the "
     "years. None of the guidebooks mentioned that place, and it was the one "
     "memory that stuck with me the most."),
    ("sofia", "How I Stopped Cramming the Night Before Exams",
     "For most of first year I treated the night before an exam as my real study "
     "session, and it never worked out well. What changed things was spacing out "
     "short review sessions across the two weeks before, even if each one was only "
     "twenty minutes. Reviewing a little bit often beats one long panic session "
     "almost every time.\n\nThe other change was switching from rereading notes to "
     "testing myself with practice questions. Rereading feels productive because "
     "the material looks familiar, but it does not tell you what you actually "
     "remember under pressure. Once I started quizzing myself, I could tell "
     "exactly which topics needed more time instead of guessing."),
    ("liam", "Why I Switched From Running to Swimming",
     "I ran for years and loved it right up until my knees started reminding me "
     "that I was not twenty anymore. Swimming was the obvious replacement, but it "
     "took a few frustrating weeks before it stopped feeling like drowning with "
     "extra steps. Once the breathing clicked, it became the one workout I "
     "actually look forward to.\n\nWhat surprised me most was how much it helped "
     "recovery from everything else. Lifting days feel less brutal the next "
     "morning, and I sleep better on the nights I swim compared to the nights I "
     "only lift. If your joints are starting to complain, it might be worth "
     "trying before you give up on training altogether."),
    ("nadia", "Shooting Street Photos Without Feeling Awkward",
     "The hardest part of street photography was never the camera settings, it "
     "was working up the nerve to point a lens at strangers. What helped was "
     "starting with wide shots of a scene rather than close portraits, so I could "
     "practice without making anyone feel singled out. Confidence came slowly, "
     "one roll of film at a time.\n\nI also learned to ask when a moment felt "
     "worth asking for. Most people say yes, and the photos where I actually "
     "talked to someone turned out better than the ones I grabbed quickly and "
     "nervously. Respect goes a long way, and it usually makes for a better "
     "picture too."),
    ("bob", "My Mechanical Keyboard Rabbit Hole",
     "It started with one keyboard that felt nicer to type on than my old laptop. "
     "Three keyboards and two soldering kits later, I understand why people call "
     "this a hobby instead of a purchase. Every switch type feels a little "
     "different, and once you notice that, it is hard to stop comparing them.\n\n"
     "The part I did not expect was how much the sound matters to me now. I built "
     "one board specifically to sound quiet for late night typing and another "
     "just because I liked the deep thock of a particular switch. My partner "
     "thinks this is ridiculous, and honestly she might be right."),
    ("alice", "Meal Prep for People Who Hate Meal Prep",
     "I tried the full Sunday meal prep routine for exactly one week before I gave "
     "up on cooking five identical lunches at once. What actually stuck was "
     "prepping components instead of full meals: a grain, a protein, and a sauce, "
     "then mixing them differently through the week so lunch never feels like the "
     "same box twice.\n\nHaving one good sauce in the fridge does more work than "
     "people expect. A single batch of a peanut based sauce turned plain rice and "
     "vegetables into something I actually wanted to eat on a Wednesday, which is "
     "usually the day I give up and order takeout."),
    ("morgan", "A Weekend Trip to the Blue Mountains",
     "We left before sunrise so we could catch the view from the top before the "
     "clouds rolled in, and it was worth every minute of lost sleep. The trail was "
     "steeper than the map suggested, but the coffee farms along the way gave us "
     "plenty of excuses to stop and pretend we were just admiring the "
     "scenery.\n\nBy the time we got back down, my legs were done for the day, "
     "but I was already planning when to go back. Some trips you finish and feel "
     "satisfied. This one left me wanting more, which might be the better outcome "
     "anyway."),
    ("priya", "Building a Study Group That Actually Studies",
     "My first study group turned into a weekly chat session with snacks, which "
     "was fun but did not help anyone pass the exam. The group that actually "
     "worked had one rule: the first twenty minutes were silent individual "
     "review, and only after that did we start comparing notes and asking "
     "questions out loud.\n\nHaving a shared document where everyone added one "
     "question they were stuck on also made a difference. It meant the "
     "discussion time went straight to the hard parts instead of circling back to "
     "things most of us already understood."),
]

# (post title, author username, body)
# First three comments are the original seed (unchanged). The rest are fabricated,
# ordinary-sounding replies (2-4 per post) spread across the new users so every
# post has at least two comments, matching the richer demo volume.
COMMENTS = [
    ("Welcome to SimpleBlog", "alice", "Great to be here!"),
    ("Welcome to SimpleBlog", "bob", "Looking forward to reading more."),
    ("Welcome to SimpleBlog", "sofia", "Looking good so far, excited to see more posts."),
    ("Writing your first post", "bob", "Thanks, this was helpful."),
    ("Writing your first post", "priya", "This explains exactly what I needed, thanks!"),
    ("Join the conversation", "jamal", "Hey everyone, happy to be part of this blog."),
    ("Join the conversation", "nadia", "Following along, looking forward to more discussions."),
    ("Five Browser Extensions That Actually Save Time", "bob",
     "The tab manager tip alone was worth reading this."),
    ("Five Browser Extensions That Actually Save Time", "liam",
     "I need to try that reading mode extension, my browser is a mess."),
    ("Five Browser Extensions That Actually Save Time", "sofia",
     "Added the password manager to my list, thanks for the rundown."),
    ("A Lazy Sunday Curry That Never Fails", "alice",
     "Tried this last weekend and the onions really do make the difference."),
    ("A Lazy Sunday Curry That Never Fails", "jamal",
     "Freezing a double batch is such a good idea, stealing that."),
    ("Three Days in Kingston: What I'd Do Differently", "nadia",
     "That unplanned bakery story is the best part of any trip."),
    ("Three Days in Kingston: What I'd Do Differently", "morgan",
     "Kingston traffic is no joke, good tip about picking neighborhoods."),
    ("Three Days in Kingston: What I'd Do Differently", "sofia",
     "Adding this to my travel list for next year."),
    ("How I Stopped Cramming the Night Before Exams", "liam",
     "Spacing out review instead of cramming changed my grades too."),
    ("How I Stopped Cramming the Night Before Exams", "priya",
     "Practice questions over rereading, finally someone said it."),
    ("Why I Switched From Running to Swimming", "bob",
     "My knees agree with everything in this post."),
    ("Why I Switched From Running to Swimming", "nadia",
     "Swimming for recovery makes a lot of sense, might try it."),
    ("Shooting Street Photos Without Feeling Awkward", "morgan",
     "Asking first is such an underrated tip, applies to more than photos."),
    ("Shooting Street Photos Without Feeling Awkward", "jamal",
     "Street photography always intimidated me, this helps."),
    ("My Mechanical Keyboard Rabbit Hole", "alice",
     "The sound thing is real, I went down this same hole with my own keyboard."),
    ("My Mechanical Keyboard Rabbit Hole", "sofia",
     "Three keyboards later and still going, classic hobby creep."),
    ("My Mechanical Keyboard Rabbit Hole", "liam",
     "Which switch ended up being your favorite?"),
    ("Meal Prep for People Who Hate Meal Prep", "priya",
     "Prepping components instead of full meals is such a smarter approach."),
    ("Meal Prep for People Who Hate Meal Prep", "bob",
     "That peanut sauce idea sounds like it would save my Wednesdays too."),
    ("A Weekend Trip to the Blue Mountains", "jamal",
     "Early sunrise hikes are always worth it, great photos must have come out of this."),
    ("A Weekend Trip to the Blue Mountains", "liam",
     "Steep trail plus coffee farms sounds like the perfect mix."),
    ("A Weekend Trip to the Blue Mountains", "nadia",
     "Adding Blue Mountains to my list after reading this."),
    ("Building a Study Group That Actually Studies", "sofia",
     "The silent review rule is genius, stealing this for my group."),
    ("Building a Study Group That Actually Studies", "admin",
     "Great tips, thanks for sharing with the community."),
]


def build(path=DEFAULT_DB):
    if os.path.exists(path):
        os.remove(path)
    conn = sqlite3.connect(path)
    try:
        conn.executescript(SCHEMA)
        conn.executemany("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", USERS)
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
