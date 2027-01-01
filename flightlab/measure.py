"""Recompute the original per-segment statistics using relative timestamps."""
from collections import defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path

from .rules import check_run, require

DATA = Path(__file__).resolve().parents[1] / "data"


def p95(values):
    return round(sorted(values)[math.ceil(len(values) * .95) - 1], 4)


def segment(solver, guest):
    # The last solver record wins for a repeated step. Every guest row counts.
    for stream in (solver, guest):
        require(len(stream) > 90, "short segment")
        require(all(a[0] <= b[0] and a[1] <= b[1] for a, b in zip(stream, stream[1:])),
                "nonmonotonic samples")
    lookup = {s[1]: s for s in solver}
    pairs = [(lookup[g[1]], g) for g in guest if g[1] in lookup]
    require(len(pairs) > 12, "insufficient matching steps")
    gaps = [(b[0] - a[0]) / 10000 for a, b in zip(guest, guest[1:])]
    elapsed = (guest[-1][0] - guest[0][0]) / 1e7
    lag = [s[1] - s[3] for s in solver]
    require(elapsed > 0 and min(lag) >= 0 and max(lag) < 100, "time or input age")
    return dict(pairs=len(pairs), hz=(len(guest) - 1) / elapsed,
                projectionMs95=p95([(g[0] - s[0]) / 10000 for s, g in pairs]),
                ageSteps95=p95(lag), maxGapMs=max(gaps),
                nativePairMaxM=max(abs(s[2] - g[2]) for s, g in pairs))


def analyze(path):
    """Measure custom captures independently of the bundled two-run fixture."""
    fields = "run,leg,phase,stream,ticks,step,range_m,source".split(",")
    streams = defaultdict(list)
    previous = {}
    groups = set()
    with Path(path).open(newline="", encoding="utf-8") as file:
        reader = csv.reader(file, strict=True)
        require(next(reader, None) == fields, "unexpected header")
        for record in reader:
            require(len(record) == len(fields), "unexpected field count")
            run, leg, phase, role, ticks, step, distance, source = record
            require(phase in ("close", "away") and role in ("solver", "guest"), "bad stream")
            run, leg, ticks, step = map(int, (run, leg, ticks, step))
            distance = float(distance)
            require(run >= 0 and leg > 0 and step >= 0, "negative index or invalid leg")
            require(math.isfinite(distance) and distance >= 0, "invalid distance")
            require((source == "") == (role == "guest"), "unexpected source")
            source = int(source) if role == "solver" else None
            if source is not None:
                require(source >= 0, "negative input step")
            order = (leg, int(phase == "away"))
            last = previous.get((run, role))
            if last:
                require(last[0] <= order and last[1] <= ticks and last[2] <= step, "timeline")
            elif role == "solver":
                require(ticks == 0, "solver origin must be zero")
            previous[run, role] = order, ticks, step
            groups.add((run, leg, phase))
            streams[run, leg, phase, role].append((ticks, step, distance, source))
    require(groups, "empty capture")
    result = {}
    for key in sorted(groups, key=lambda k: (k[0], k[1], k[2] == "away")):
        result["/".join(map(str, key))] = segment(streams[*key, "solver"], streams[*key, "guest"])
    return result


DIGESTS = {
    "frames.csv": "4ec738487e05e276acc8a1035609b7ee99b936ac0293680abcc71f87e82790ac",
    "rally.json": "99ad5f71647b578be1751230d1bd5aee5ac632e3060e64a852f0b247e39f2d1e",
}


def replay(directory=DATA):
    for name, digest in DIGESTS.items():
        raw = (directory / name).read_bytes().replace(b"\r\n", b"\n")
        require(hashlib.sha256(raw).hexdigest() == digest, f"fixture digest changed for {name}")
    runs = json.loads((directory / "rally.json").read_bytes())
    require([r["run"] for r in runs] == list(range(300, 310)), "attempt coverage")
    for row in runs:
        check_run(row)
    selected = runs[-2:]
    require(selected[0]["revision"] == selected[1]["revision"] ==
            "09947eef4090c8e65a03191582debc4dbb0cad7b", "mixed revisions")
    streams = analyze(directory / "frames.csv")
    with (directory / "frames.csv").open(newline="", encoding="utf-8") as file:
        require(sum(1 for _ in file) == 7876, "unexpected frame count")
    segments = []
    for row in selected:
        for i, expected in enumerate(row["segments"]):
            key = row["run"], i // 2 + 1, ("close", "away")[i % 2]
            actual = streams.pop("/".join(map(str, key)), None)
            require(actual == expected, f"measurement differs for {key}")
            segments.append(actual)
    require(not streams, "unrecognized segment")
    return dict(attempts=len(runs), failures=[r["run"] for r in runs if r["outcome"] == "FAIL"],
                measuredRuns=[r["run"] for r in selected], steps=sum(r["steps"] for r in selected),
                segments=len(segments), pairs=sum(s["pairs"] for s in segments),
                worstSegmentP95ms=max(s["projectionMs95"] for s in segments),
                worstInputP95steps=max(s["ageSteps95"] for s in segments),
                maxGapMs=max(s["maxGapMs"] for s in segments))
