import csv
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

from flightlab.__main__ import chart, compare
from flightlab.measure import DATA, analyze, replay, segment


class Capture(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.path = Path(scratch.name) / "frames.csv"
        with (DATA / "frames.csv").open(newline="") as src:
            self.rows = list(csv.reader(src))

    def capture(self):
        with self.path.open("w", newline="") as out:
            csv.writer(out).writerows(self.rows)
        return analyze(self.path)

    def test_guest_offset(self):
        before = self.capture()
        for row in self.rows:
            if row[3] == "guest":
                row[4] = str(int(row[4]) + 20000)
        after = self.capture()
        for delta in compare(after, before).values():
            self.assertAlmostEqual(delta["projectionMs95"], 2)
            self.assertEqual(delta["pairs"], 0)
            self.assertEqual(delta["maxGapMs"], 0)
        after.pop("308/1/away")
        with self.assertRaisesRegex(ValueError, "keys"):
            compare(after, before)

    def test_shifted_origin(self):
        for row in self.rows[1:]:
            row[4] = str(int(row[4]) + 10)
        with self.assertRaisesRegex(ValueError, "origin"):
            self.capture()

    def test_cross_phase_time(self):
        first = next(r for r in self.rows if r[2] == "away")
        first[4] = "1"
        with self.assertRaisesRegex(ValueError, "timeline"):
            self.capture()

    def test_missing_stream(self):
        self.rows = [r for r in self.rows if r[:4] != ["308", "1", "close", "guest"]]
        with self.assertRaisesRegex(ValueError, "short"):
            self.capture()

    def test_schema(self):
        guest = next(r for r in self.rows if r[3] == "guest")
        guest[7] = "2"
        with self.assertRaises(ValueError):
            self.capture()
        guest[7] = ""
        self.rows[1][6] = "NaN"
        with self.assertRaises(ValueError):
            self.capture()
        self.rows[0].append("extra")
        with self.assertRaisesRegex(ValueError, "header"):
            self.capture()

    def test_unmeasured_edit(self):
        # Even a byte change that parses to the same number invalidates the fixture.
        self.rows[1][6] += "0"
        self.capture()
        (self.path.parent / "rally.json").write_bytes((DATA / "rally.json").read_bytes())
        with self.assertRaisesRegex(ValueError, "digest"):
            replay(self.path.parent)

    def test_repeated_steps(self):
        solver = [(i * 10000, i, 0, i) for i in range(100)]
        solver.insert(0, (0, 0, 9, 0))
        guest = [(t, i, r, None) for t, i, r, _ in solver[1:]]
        guest.insert(0, guest[0])
        result = segment(solver, guest)
        self.assertEqual(result["pairs"], 101)
        self.assertEqual(result["nativePairMaxM"], 0)

    def test_signed_svg(self):
        data = self.capture()
        data["308/1/away"]["projectionMs95"] = -3
        svg = ElementTree.fromstring(chart(data))
        self.assertEqual(len(svg.findall(".//{*}rect")), 9)
        self.assertIn("-3.0000", "".join(svg.itertext()))
