# Where agreement breaks down

All game observations here concern KSP 1.12.5.03190 on Windows. Numbers for Rally runs 308 and 309 can be checked against the released summaries and relative frames as described in [Reproduce the measurements](reproduce.md). Other observations are historical findings from private experiments. Their raw inputs and live harnesses are unavailable in this checkout. The replication suggestions describe experiments a developer could instrument independently.

## Physics synchronization

A supported craft appeared to acquire 2.7–4.4 m/s in remote velocity fields. In the surface experiment with LMP 0.29.2 and changes 0001–0008, the position followed the surface while orbital extrapolation continued to change velocity. Reconstructing velocity from transmitted surface motion and body rotation removed the persistent offset in the measured case. Three transient packed or unloaded samples remained during return. The field discrepancy alone cannot establish that the hull fell through water.

For an independent check, vary packet age over a stationary floating craft, log the visual pose, native velocity and rigidbody separately and sample again after a physics tick. Can this preserve nonzero motion on a moving surface?

A later orbital example exposed another ambiguity. Reinterpreting the same run 302 packet in common axes changed transverse separation from 48.047 m to 0.129 m. This was an offline coordinate comparison. Track true trajectory error separately from basis conversion. In run 308 a warm transfer at step 926 showed a predicted radial change of 0.135952 m/s, zero in the public velocity field and about 0.067976 m/s in weighted body velocity. Compare the first five fixed steps after warm and cold starts. Contact solver state and long-term drift remain open.

## Simulation authority transfer

Two solvers can apply the same interaction twice. Early flight-zone work (`7ecb5f1`) demonstrated consolidation during an encounter. The later server-authority profile (`9b6969c`) returned independent control through a scene change. Rally replaced that path with a hold and a common snapshot in Flight.

In run 307 (`41dbf2e`) the host retained its own bodies. At step 3743 the return check failed and revision 8 stayed on hold. Reinstalling the agreed state on both clients allowed runs 308 and 309 to finish. Reproduce the decision logic with [journal tests](../tests/test_replay.py), then compare the two strategies on identical initial states in a live rig. The first-step velocity result above remains unresolved. Does continuous host simulation work with a more precise comparison phase?

## Shared vessel control

An off-focus craft must accept the second pilot's inputs while the first pilot runs physics. A single-process prototype (`78f1f2d`) exercised alternate focus. The two-process live-authority prototype (`2854c7f`) used loopback UDP and fed the returned state into the next throttle command. A separate dual-flight trial 206 (`447d74c`) recorded an ignition request at step 964 and engine response at 966. Replacing unused continuous commands with newer ones makes sequence gaps an unreliable packet-loss metric.

For Rally, compare command source steps with their solver steps. Across eight segments the largest segment p95 was four steps, roughly 80 ms simulated. This excludes human reaction, keyboard sampling and monitor latency. Can a manual pilot maintain control after deliberate input silence?

## Docking and undocking consistency

A successful port joint can precede consistent serialized state. In run 304 (`2cbd36c`) a guest observed 18 parts and two occupied seats while the cached representation still held nine parts and the crew count read one. The guest rebuilt its crew list and vessel snapshot before voting. The host applied the separation impulse once. The guest mirrored the graph without duplicating that force.

Compare graph membership before capture, after the joint, after cache refresh and after split. Reject reuse of a retired child address. Runs 308 and 309 logged two captures and two splits each with 18 parts at every released boundary. [Frame tests](../tests/test_checkpoint.py) check synthetic identity changes. The counts in the public summaries alone cannot prove individual identity. Reversed dominant ports and arbitrary assemblies need new tests.

## Multiplayer time synchronization

Changing time scales can leave peers on different timelines. In an early two-process test with LMP 0.29.2 and 0001, the reported time gap was 24.100 s before synchronization and 0.015 s afterwards. In a separate 0001–0010 experiment (`af4d184`), a 5× excursion followed by peer sync and rejoin restored the timeline. The planned five-second window took 6.027818 s and failed its duration criterion. No live cross-client body samples qualified there.

Repeat with an independent wall clock and a shared-time marker. Measure separation before and after the sync, including exits. The later near-field study (`8acca49`) measured port speed 0.9022565 m/s after a peer left against a 0.25 m/s limit. No claim of contact safety follows from clock agreement. Rally only checks elapsed time against fixed steps.

## Persistent world consistency

An acknowledged action can be repeated after a restart if the order and its outcome are persisted separately. The durable-world prototype (`6106186`) tracked a chain of 82 revisions over 12 launches. Across its broader 26 attempts there were ten completed checks, eight induced failures, six failures, one partial and one pre-launch block. Recovery after a recorded request did not require applying thrust again in the tested case.

Rally instead requires a completed, twice-separated world. Run 309 started from 308 revision 18 in fresh processes. The private checks compared game bytes, eight bodies and time. Public tests replay the transaction rules and roll back a split with a missing order. To extend this, interrupt before and after the order commit and compare resource totals and command receipts. Restart while still docked remains unverified.

## Recovery after disconnection

In the reentry profile (`95610a3`), a surviving process took over the group and a fresh pilot rejoined. Recovery depended on a saved proposal, matching motion and an independent membership witness. A failure before those writes can still lose an event. Exercise both sides of that boundary and verify that a recorded undock is never issued again. Rally has no general mid-capture recovery guarantee.

An independent physical two-computer study of integrations 0030 and 0032 recorded timeouts. Sender-side UDP completion did not establish delivery to the server socket. The failing network component was not identified. Measure both ends with a new run before attributing loss to any layer. The orbital loopback samples cannot resolve this.

## Reproducible multiplayer testing

Preserve failures across revisions. In Rally, 300 failed during startup, 301 at frame alignment, 302 at velocity-frame agreement, 303 at station identity and 307 at the exit vote. Runs 304–306 completed on earlier revisions. The final pair 308–309 ran with programmatic pilots and one prescribed orbital pair. The small, changing series cannot estimate reliability. A useful next replication would predefine a stopping rule, compare multiple seeds and retain every attempt, including pre-flight failures.
