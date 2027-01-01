# Contributing to KSP Co-op Lab

Start with [the replay](docs/reproduce.md). A useful first contribution is a small counterexample showing a decision the checker should reject.

1. State the invariant and provide the smallest synthetic input that violates it. Keep raw logs, addresses, identifiers, save files and proprietary dependencies outside the checkout.
2. Add a failing test in `tests`. Keep game-independent modules in `flightlab` and use the standard library. The parser, policy and presentation should be testable separately.
3. Run `python -B run.py --test` and `python -B run.py`. If a method changes, compare its measurements with the published fixture and explain any chart or digest changes. Report what failed before, what changed, and what remains untested. Do not silently relax a threshold to accommodate a run.
4. For new evidence, provide the build revision, process and machine counts, controls, sample selection and clock basis. Keep unsuccessful attempts. Use relative times and synthetic roles. Include only data you may redistribute.
5. For LMP changes, identify upstream prior work, target an exact revision, preserve the license, separate the test from the fix and use [the regression procedure](docs/build.md). Do not combine unrelated gameplay changes.

Keep pull requests focused and explain any changes to compatibility or data format. Submit only material you have the right to contribute under the applicable repository license. For private concerns follow [Security](SECURITY.md).
