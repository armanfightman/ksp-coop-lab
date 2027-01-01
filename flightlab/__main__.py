"""Audit the sample or compare two captures with matching segment keys."""
import argparse
import csv
import json
from pathlib import Path

from .measure import DATA, analyze, replay


def compare(current, baseline):
    if current.keys() != baseline.keys():
        raise ValueError("run, leg and phase keys must match")
    return {key: {metric: value - baseline[key][metric] for metric, value in row.items()}
            for key, row in current.items()}


def chart(rows):
    """Render a signed, zero-based bar chart in milliseconds."""
    limit = max(1, max(abs(row["projectionMs95"]) for row in rows.values()))
    height = 88 + 34 * len(rows)
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 {height}">',
             '<title>Guest minus solver time at matching steps, segment p95 in ms</title>',
             '<rect width="100%" height="100%" fill="#f3f6f9"/>',
             '<g font-family="sans-serif" font-size="15" fill="#172944">',
             '<text x="20" y="28" font-weight="bold">Projection interval · p95 in ms</text>',
             '<text x="20" y="54">Run / leg / phase</text>',
             '<text x="395" y="54">0</text>',
             f'<path d="M400 60 V{height-10}" stroke="#516982"/>']
    for i, (key, row) in enumerate(rows.items()):
        y = 81 + i * 34
        value = row["projectionMs95"]
        width = 218 * value / limit
        x = 400 + min(width, 0)
        lines.extend([f'<text x="20" y="{y}">{key}</text>',
                      f'<rect x="{x:.2f}" y="{y-15}" width="{abs(width):.2f}" height="19" fill="#087772"/>',
                      f'<text x="730" y="{y}" text-anchor="end">{value:.4f}</text>'])
    return "\n".join([*lines, "</g>", "</svg>", ""])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, help="analyze a capture with the documented schema")
    parser.add_argument("--compare", type=Path, help="subtract the corresponding baseline metrics")
    parser.add_argument("--svg", type=Path, help="write the current p95 chart to a new file")
    args = parser.parse_args()
    try:
        summary = replay() if not args.csv else None
        rows = analyze(args.csv or DATA / "frames.csv")
        result = summary or {"measurements": rows}
        if args.compare:
            result["delta"] = compare(rows, analyze(args.compare))
        if args.svg:
            with args.svg.open("x", encoding="utf-8", newline="\n") as output:
                output.write(chart(rows))
        print(json.dumps(result, indent=2, allow_nan=False))
    except (csv.Error, OSError, ValueError, OverflowError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
