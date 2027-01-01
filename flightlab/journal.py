"""A reduced SQLite replay of the Rally hold, grant and receipt rules.

This model consumes summaries. It cannot verify the original game snapshot.
"""
import sqlite3

from .rules import check_run, require

PLAN = (
    ("solo", "AB"), ("ENTER", "--"), ("close", "AA"), ("DOCK", "--"),
    ("station", "AA"), ("SPLIT", "--"), ("away", "AA"), ("LEAVE", "--"),
) * 2 + (("coast", "AB"), ("FINISH", "--"))


def create(db):
    db.executescript("""
        CREATE TABLE world (
            rev INTEGER PRIMARY KEY, phase TEXT NOT NULL, owners TEXT NOT NULL,
            step INTEGER NOT NULL
        );
        CREATE TABLE orders (
            requested INTEGER PRIMARY KEY, applied INTEGER UNIQUE
        );
    """)


def append(db, phase, step, votes=()):
    """Commit a transition and any corresponding pilot order together."""
    with db:
        seq = db.execute("SELECT COUNT(*) FROM world").fetchone()[0]
        require(seq < len(PLAN) and PLAN[seq][0] == phase, "unexpected transition")
        owners = PLAN[seq][1]
        previous = db.execute("SELECT step FROM world WHERE rev=?", (seq,)).fetchone()
        last = previous[0] if previous else 0
        if owners == "--":
            require(step > last and not votes, "hold needs a new sample")
        else:
            require(step == last and votes == votes_for(phase, seq), "missing agreement")
        db.execute("INSERT INTO world VALUES (?,?,?,?)", (seq + 1, phase, owners, step))
        if phase == "station":
            db.execute("INSERT INTO orders VALUES (?,NULL)", (seq + 1,))
        if phase == "SPLIT":
            changed = db.execute("UPDATE orders SET applied=? WHERE requested=? AND applied IS NULL",
                                 (seq + 1, seq)).rowcount
            require(changed == 1, "no pending undock")


def votes_for(phase, seq):
    if seq == 0:
        return ("READY", "READY")
    return ("ACK", "UNDOCK" if phase == "station" else "ACK")


def replay(db, row):
    check_run(row)
    require(row["outcome"] == "SCENARIO", "no complete history")
    events = iter(row["boundaries"])
    step = 0
    for i, (phase, owners) in enumerate(PLAN):
        if owners == "--":
            step = next(events)[1]
            append(db, phase, step)
        else:
            append(db, phase, step, votes_for(phase, i))
    orders = db.execute("SELECT * FROM orders ORDER BY requested").fetchall()
    require(orders == [(5, 6), (13, 14)], "receipt mismatch")
    return orders
