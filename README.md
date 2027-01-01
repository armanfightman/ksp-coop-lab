# KSP Co-op Lab

**Independent research and reproducible testing tools for cooperative gameplay in Kerbal Space Program 1.** The measurements target KSP 1.12.5. Recalculate flight measurements, test the rules for switching physics owners, or reproduce two isolated Luna Multiplayer regressions. No game installation is needed for these checks.

When two spacecraft dock, both clients can see the same port close and still disagree about the crew, the surviving vessel or who should apply the separation impulse. This project investigates how to catch those disagreements before granting the next pilot control.

## Try it in a minute

From the repository root with CPython 3.12 or 3.13 and its standard library, run

```sh
python -B run.py
python -B run.py --test
```

The first command audits ten recorded attempts and recomputes eight approach and departure segments from [relative samples](data/frames.csv). Expect **1,120 matched pairs**, **14,851 physics steps** across runs 308 and 309, and failures **300, 301, 302, 303 and 307** across the series. A successful replay preserves those failures. The largest segment p95 is **31.8563 ms**. This measures a signed presentation interval on a shared clock, not a network ping.

![Projection interval for eight flight segments](docs/projection.svg)

To compare a capture in the same format, run `python -B run.py --csv candidate.csv --compare data/frames.csv`. A positive projection delta means the guest sample appeared later relative to its matching solver step. See the [schema and comparison rules](docs/reproduce.md) before interpreting a change.

| Question | Starting point |
|---|---|
| How were the measurements taken? | [Experiment protocol and data dictionary](docs/reproduce.md) |
| What changed at the docking boundary? | [Research results and counterexamples](docs/research.md) |
| Who owns physics, the clock and the journal? | [Network model and architecture](docs/architecture.md) |
| How can I test the LMP fixes? | [Local builds and compatibility](docs/build.md) |
| How do I add an experiment? | [Developer guide](CONTRIBUTING.md) |

## What the evidence supports

Two automated KSP processes on **one Windows machine** performed two orbital encounters per run on the final research revision. Each encounter included capture, separation and a return to independent physics. The second run resumed the first run's closed world. A first-step velocity discrepancy of about **0.136 m/s** remains open. A separate two-computer experiment with an earlier integration build lost connectivity.

The public code includes adapted motion and topology checks from the experimental coordinator, a reduced SQLite journal model, an offline measurement reader, synthetic tests and two source patches. The game plugin, live coordinator, saves, raw logs and binary distribution are outside this repository. You cannot join a game with this checkout.

## Relationship to Luna Multiplayer

[Luna Multiplayer](https://github.com/LunaMultiplayer/LunaMultiplayer) provides the underlying multiplayer mod. The patches target [0.29.2](https://github.com/LunaMultiplayer/LunaMultiplayer/tree/60a2ed5dbfdddc08536a98b999c781e3c12b0649). They address rejected coupling and an implicit control-lock release. The orbital experiment used an independent room coordinator and an LMP state projection. Applying these patches alone will not recreate that experiment.

This is independent research for KSP 1. There is no official affiliation with the game developers or the LMP maintainers. See [credits](AUTHORS.md), [license](LICENSE), [notices](THIRD_PARTY_NOTICES) and [next experiments](ROADMAP.md).
