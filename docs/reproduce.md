# Reproduce the measurements

Run `python -B -m flightlab` in the checkout. The command needs no network, writes no files and exits nonzero on disagreement. For an independent check, group [frames.csv](../data/frames.csv) by run, leg and phase, preserving row order within each stream.

| Column | Meaning |
|---|---|
| run | 308 or 309, both on research revision `09947eef4090c8e65a03191582debc4dbb0cad7b` |
| leg | First or second encounter |
| phase | Shared approach (`close`) or departure (`away`) |
| stream | Physics host (`solver`) or presentation client (`guest`) |
| ticks | Relative 100 ns units on the same machine, offset from the first included host sample for this run |
| step | Discrete physics counter, 20 ms of simulated time per step |
| range_m | Reported center separation in meters |
| source | Step of the input available to the solver, empty for guest rows |

1. Keep the last host row per step for matching. Pair every guest observation with that step if present. Keep repeated guest rows. Compute the maximum absolute difference in range and the signed guest-minus-host time delta divided by 10,000 in milliseconds.
2. Compute input age on **all** host rows as step minus source. Compute successive guest gaps on **all** guest rows, including unmatched frames. Frequency equals the number of intervals divided by elapsed seconds.
3. For each phase sort each series, select one-based rank `ceil(0.95 × N)` and round to four decimal places. Report the largest of the eight segment percentiles. Pooling all samples answers a different question.
4. Compare the six fields per segment with [rally.json](../data/rally.json). The file contains ten attempts. Failed attempts retain their outcome and source revision only. For each completion, segments are ordered close, away, close, away. Boundaries list the event, step, vessel count, part count, total monopropellant and elapsed game seconds. `guestHoldMs` measures the longest observed interval on one nonzero guest step, excluding initial load. Only the last two attempts include per-frame data here.

| Check on 308 and 309 | Expected |
|---|---:|
| Retained samples | 7,875 |
| Pairs with matching steps | 1,120 |
| Largest segment p95 projection interval | 31.8563 ms |
| Largest segment p95 command age | 4 steps |
| Largest within-segment guest gap | 84.9134 ms |

## Compare two captures

`python -B run.py --csv data/frames.csv --compare data/frames.csv --svg example.svg` is a self-comparison. All deltas should be zero. Substitute your candidate CSV for the first file. The chart shows the first capture and refuses to overwrite a file. Run `python -B run.py --svg fresh.svg` to regenerate the [reference chart](projection.svg).

Use the exact header above in the order shown in the CSV. Use nonnegative integer run IDs and steps, positive leg numbers and finite nonnegative ranges. Within each run and role, keep legs in order, close before away, with nondecreasing ticks and steps across phases. Start the solver at tick zero. Subtract the same origin from guest ticks, which may start below zero. Supply a nonnegative input step for every solver row, with input age from 0 to 99 steps. Leave guest source empty. Each included phase needs both streams, at least 91 rows each, 13 matching observations and positive guest duration.

Custom input bypasses the bundled fixture digests and event checks. The keys `run/leg/phase` must match across files. The delta is candidate minus reference for each field in its original units. A change in the number of pairs can change the percentile even if the underlying transport is unchanged. Check clock basis, sampling frequency, scene and step duration first. The default replay also checks SHA-256 after normalizing CRLF to LF. This detects incidental edits even to unmatched rows. It cannot authenticate an experiment.

## Test the failure paths

Run `python -B -m unittest discover -s tests -v`. [Replay tests](../tests/test_replay.py) change event order, inventory, clock and propellant in memory. They also remove a pending order and check transaction rollback. [Frame tests](../tests/test_checkpoint.py) build synthetic body records and vary route, epoch, step, seat order and membership. Use `python -B -m unittest discover -s tests -p test_checkpoint.py` to isolate them.

## Design an independent live replication

This requires your own instrumentation and legitimately licensed KSP copies. The private fixture and integration code are unavailable here. On a closed test setup, use two nine-part orbiters with one seat occupied on each and four dynamic bodies apiece at roughly 120 km altitude. Start with independent solvers. Record input source step, solver step, range, command receipt, crew-to-seat map, tanks, part membership and a common time reference. Approach with RCS, hold near 12 m for two simulated seconds, dock, split once per receipt and return to separate physics. Repeat twice, coast for 125 steps, close and resume in fresh processes.

Keep partial runs. Compare loaded objects with serialized membership before every vote. Check a stale generation, a missing body, a repeated order and a lost final response. A process exit code cannot validate flight. A replica using two machines must account for clock uncertainty before interpreting one-way intervals. Do not send saves, raw captures or player data with reports.
