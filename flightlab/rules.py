"""Checks on the public subset of the two-encounter journal."""
import math


def require(value, reason):
    if not value:
        raise ValueError(reason)


def check_run(row):
    """Check only fields retained in the public record. A failed attempt stays failed."""
    if row["outcome"] == "FAIL":
        require(set(row) == {"run", "revision", "outcome"}, "unexpected failure fields")
        return
    require(row["outcome"] == "SCENARIO" and row["revisions"] == 18, "unfinished run")
    sequence = ["ENTER", "DOCK", "SPLIT", "LEAVE"] * 2 + ["FINISH"]
    previous, fuel = 0, math.inf
    for expected, boundary in zip(sequence, row["boundaries"], strict=True):
        verb, tick, vessels, parts, mono, elapsed = boundary
        require(verb == expected, "out-of-order event")
        require(parts == 18 and vessels == (1 if verb == "DOCK" else 2), "topology")
        require(type(tick) is int and tick > previous, "step regression")
        require(abs(elapsed - tick * 0.02) < 0.0001, "clock drift")
        require(math.isfinite(mono) and 0 <= mono <= fuel + 1e-6, "propellant")
        if verb == "FINISH":
            require(tick == row["steps"] == previous + 125, "missing coast")
        previous, fuel = tick, mono
    require(len(row["segments"]) == 4, "incomplete encounter")
    for s in row["segments"]:
        require(s["pairs"] > 12 and 0 <= s["nativePairMaxM"] < .005, "range mismatch")
        require(0 <= s["ageSteps95"] < 100 and s["hz"] > 0, "input age or frame rate")
