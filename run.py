"""Run from a source checkout, including with an isolated Windows interpreter."""
from pathlib import Path
import sys
import unittest

if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    sys.path.insert(0, str(root))
    if sys.argv[1:] == ["--test"]:
        suite = unittest.defaultTestLoader.discover(str(root / "tests"))
        if not suite.countTestCases():
            raise SystemExit("No tests discovered")
        raise SystemExit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
    from flightlab.__main__ import main
    main()
