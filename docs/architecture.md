# Physics ownership and the network boundary

## The orbital experiment

Two pilots can each have an active vessel without each running the same collision. In the Rally profile, control inputs and permission to integrate physics are separate. A room coordinator serializes changes in membership and permissions. KSP on the elected host integrates the joint system.

```mermaid
flowchart LR
    B["Guest KSP · controls and display"] -->|commands| C["Room coordinator"]
    C -->|accepted input| A["Host KSP · stock solver"]
    A -->|motion and topology| C
    C -->|committed state| B
    C -->|hold or grant| A
    C -->|transaction| J[("SQLite WAL")]
    C -->|project and read back| L["Local LMP state and locks"]
```

The arrows describe responsibilities. Commands and frames used local TCP in this profile. Earlier live-authority experiments used loopback UDP. Ordinary LMP traffic and the physical-machine transport study are separate paths. The room journal and LMP projection are separate processes. Failed readback blocks a grant. A crash between those writes still needs reconciliation.

## One encounter

```mermaid
stateDiagram-v2
    Separate --> HoldEntry: converging
    HoldEntry --> Shared: both acknowledge
    Shared --> HoldDock: native capture
    HoldDock --> Station: agree and record undock order
    Station --> HoldSplit: commit result once
    HoldSplit --> Depart: both acknowledge split
    Depart --> HoldExit: receding
    HoldExit --> Separate: release two solvers
```

In separate flight each client solves its own vessel and keeps its peer packed. The coordinator samples the approach every 25 steps. The tested entry corridor required distance below 103 m and radial speed below −3 m/s. Departure required at least 85 m and increasing distance. These direction-dependent gates describe a particular orbital pair.

A hold revokes physics rights. The coordinator merges the two owners' proposals and binds the snapshot to its predecessor, step, membership and motion evidence. Both clients must accept it before a grant. In shared flight A integrates both craft. B supplies fresh control samples, displays returned poses and does not apply the separation impulse a second time. A persistent order, unlike a continuous input sample, needs a unique receipt.

| Revisions | Decision | Solvers |
|---|---|---|
| 1, 9 | Separate flight | A and B |
| 2, 10 | Enter hold | None |
| 3, 11 | Shared approach | A |
| 4, 12 | Docked graph under review | None |
| 5, 13 | Station grant and undock request | A |
| 6, 14 | Split graph and receipt | None |
| 7, 15 | Shared departure | A |
| 8, 16 | Exit hold | None |
| 17, 18 | Coast, then finish | Both, then neither |

## What this checkout implements

- [measure.py](../flightlab/measure.py) matches steps and recomputes statistics. [rules.py](../flightlab/rules.py) checks the released boundary counts, elapsed time and propellant totals. These counts cannot establish part identity.
- [journal.py](../flightlab/journal.py) reconstructs the transition order and writes a synthetic two-vote protocol in SQLite. Orders and transitions share a transaction. The model generates the votes and does not attest to the original clients.
- [checkpoint.py](../flightlab/checkpoint.py) and [motion.py](../flightlab/motion.py) check typed snapshots and little-endian frames. Each envelope contains one or two length-prefixed frames. A route identifier, generation, step and universal time bind each frame to an expected boundary. Parts, tanks and dynamic bodies are checked against the supplied snapshot. This is a fixture-specific consistency check for local data, without peer authentication.
- [The component harness](../coupling/Program.cs) exercises both LMP coupling entry points. [The lock patch](../patches/0006.patch) includes a separate MSTest fixture using the server's outbound queue and codec.

The live implementation also checked complete game bytes, predecessor digests, client completion records and the projected LMP state. No live network listener or game deserializer is included.
