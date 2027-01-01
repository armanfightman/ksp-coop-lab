# Changes

## Unreleased · first source edition

- Extracted the orbital checkpoint and topology checks from the private experimental coordinator. Added game-independent fixtures for two solvers and invalid handoffs.
- Added a SQLite example of hold, grant and split transactions, including rollback on a missing pilot order.
- Published-format data now cover ten attempts and relative frame timing for the final pair. The reader verifies the per-segment measurements.
- Isolated the rejected-coupling and control-lock changes against LMP 0.29.2. The regression runner checks failure names and source fingerprints before applying either production change.

- Added capture comparison, timeline and fixture integrity checks, a reproducible SVG and an entry point for isolated Python installations.

Historical experiments are described in [Research](docs/research.md). This edition has no live multiplayer release.
