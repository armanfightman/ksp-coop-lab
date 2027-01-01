import json
import sqlite3
import unittest
from contextlib import closing

from flightlab import journal
from flightlab.measure import DATA, p95, replay
from flightlab.rules import check_run


class Measurements(unittest.TestCase):
    def setUp(self):
        self.row = json.loads((DATA / "rally.json").read_bytes())[-1]

    def test_published_measurements(self):
        self.assertEqual(replay(), dict(
            attempts=10, failures=[300, 301, 302, 303, 307], measuredRuns=[308, 309],
            steps=14851, segments=8, pairs=1120, worstSegmentP95ms=31.8563,
            worstInputP95steps=4, maxGapMs=84.9134))

    def test_nearest_rank(self):
        self.assertEqual(p95(list(range(20))), 18)

    def test_reject_corrupt_history(self):
        for index, value in enumerate(["DOCK", 0, 1, 17, -1, 0]):
            with self.subTest(field=index), self.assertRaises(ValueError):
                row = json.loads(json.dumps(self.row))
                row["boundaries"][0][index] = value
                check_run(row)

    def test_no_fuel_creation(self):
        self.row["boundaries"][1][4] += 100
        with self.assertRaisesRegex(ValueError, "propellant"):
            check_run(self.row)

    def test_missing_finish(self):
        self.row["boundaries"].pop()
        with self.assertRaises(ValueError):
            check_run(self.row)

    def test_no_extra_vote_after_finish(self):
        with closing(sqlite3.connect(":memory:")) as db:
            journal.create(db)
            self.assertEqual(journal.replay(db, self.row), [(5, 6), (13, 14)])
            with self.assertRaises(ValueError):
                journal.append(db, "solo", self.row["steps"], ("ACK", "ACK"))

    def test_reject_single_vote(self):
        with closing(sqlite3.connect(":memory:")) as db:
            journal.create(db)
            journal.append(db, "solo", 0, ("READY", "READY"))
            journal.append(db, "ENTER", 1)
            with self.assertRaises(ValueError):
                journal.append(db, "close", 1, ("ACK",))
            self.assertEqual(db.execute("SELECT owners FROM world WHERE rev=2").fetchone(), ("--",))

    def test_missing_order_rolls_back_split(self):
        with closing(sqlite3.connect(":memory:")) as db:
            journal.create(db)
            for i, (verb, owners) in enumerate(journal.PLAN[:5]):
                votes = () if owners == "--" else journal.votes_for(verb, i)
                journal.append(db, verb, (i + 1) // 2, votes)
            with db:
                db.execute("DELETE FROM orders")
            with self.assertRaisesRegex(ValueError, "pending"):
                journal.append(db, "SPLIT", 3)
            self.assertEqual(db.execute("SELECT MAX(rev) FROM world").fetchone(), (5,))
