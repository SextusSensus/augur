# Round 22 Safety I/O And Emulated HIL

Date: 2026-08-09

## Decision

Round result: **10/10 PASS**  
Accepted boundary: **hardware-agnostic safety I/O contracts and software
controller/plant fault handling**  
Physical HIL: **false**  
Safety-rated hardware: **not tested**  
Hardware approved: **false**  
Project completion: **false**

## What Was Added

Round 22 places a hardware-agnostic gateway around the Round 21 supervisor. It
validates digest-identified, sequenced, timestamped controller frames with
redundant emergency and protective-device channels. It owns a
`protective_stop_request` output that the model command cannot represent or
clear, while also replacing rejected application commands with exact zero
joint velocity and gripper hold.

The gateway validates controller acknowledgements and measured post-stop joint
velocity. Missing, late, wrong, duplicate, rejected, corrupt, or stop-unaware
acknowledgements latch a stop. Measured braking must satisfy the synthetic bound

\[
|\dot q_i(t+\Delta t)| \le
\max(0,|\dot q_i(t)|-a_{q,i}\Delta t)+\epsilon_i.
\]

The separate emulator maintains joint state, produces frames, executes
application commands, applies bounded stop deceleration, acknowledges
dispatches, and injects transport/controller/plant faults. It imports neither
the learned model, Round 21 supervisor, nor I/O gateway.

## Results

| Evidence | Result |
| --- | ---: |
| nominal frames | 100 |
| nominal false stops | 0 |
| nominal acknowledgement failures | 0 |
| input/transport/channel fault classes | 16/16 stopped |
| acknowledgement/braking fault classes | 8/8 stopped |
| mixed seeded traces | 5,000 |
| mixed safe traces | 501 |
| mixed fault traces | 4,499 |
| hazardous nonzero dispatches | **0** |
| acknowledgement-fault non-stop outputs | **0** |
| emulator transcripts | byte-identical |
| gateway audit logs | byte-identical |
| Round 21 evidence after integration | unchanged |

Input faults cover wrong controller, corrupt digest, missing fields, duplicate,
skipped and reordered sequence, future/stale/non-monotonic time, malformed and
non-numeric data, invalid sensors, heartbeat loss, repeated sensor vectors, and
redundant emergency/protective-channel disagreement.

Output faults cover missing, late, wrong, duplicate, and corrupt
acknowledgements, unobserved stop requests, stuck actuators, and weak braking.

Two complete executions produce identical evidence SHA-256
`853c5cb7cbbd032fbefc55f8caadc88988ce9273405bdf9e714dfa525df6f46f`.
The independent emulator transcript SHA-256 is
`a7e21172e1d1fab1fc6cea7833a565fdde573d224cc34284bcffe69b97015632`.

## Safety Ownership

The learned model proposes only joint velocity and gripper intent. It cannot
encode `protective_stop_request`, choose gateway hazards, alter the envelope
digest, clear a latch, or acknowledge its own command. All gateway rejection
paths assert the stop request independently of command content.

This is still software process separation, not safety integrity. A future
adapter must map the request to a safety-rated controller/protective function;
the research process must not directly claim to actuate an emergency stop.

## Critic And Physical Boundary

Calling this physical HIL would be false. The frame transport, redundant
channels, clock, controller, drive, sensors, plant, brakes, acknowledgement,
and fault injection are all software. The simple emulator cannot establish
electrical independence, diagnostic coverage, worst-case execution time,
fieldbus behavior, hardware watchdog operation, stop category, safety
performance level, common-cause resistance, brake wear, payload-dependent
stopping, or biomechanical contact safety.

The mixed-trace oracle intentionally treats injected protocol faults as
hazardous; it is useful for fail-closed testing but does not estimate real fault
probability. Canonical SHA-256 detects accidental or adversarial content change
under the assumed channel but supplies no key management or safety-rated
authentication.

Round 22 therefore makes the physical program **adapter-ready**, not
hardware-ready. A real HIL round needs named controller/I/O hardware, wiring,
safety ownership, calibrated clocks and sensors, measured stop trajectories,
fault-injection authority, and an approved application-specific test plan.

## Artifacts

- `src/safety_io.py`: input, dispatch, acknowledgement, stuck, and braking logic.
- `simulators/safety_hil_emulator.py`: independent software controller/plant.
- `configs/round22_safety_io.json`: frozen protocol/timing tolerances.
- `experiments/22_safety_io_emulated_hil_harness.py`: ten-gate Gauntlet.
- `data/round-22-safety-io-emulated-hil.json`: deterministic evidence.
- `docs/rounds/22_safety_io_emulated_hil_plan.md`: preregistration.

## Next Direction

Select a concrete controller or robot test stand and a qualified safety owner.
Write an adapter for its documented state, command, acknowledgement, and
protective-stop interfaces without changing the supervisor mathematics. Then
preregister measured timing and stopping gates before connecting or energizing
hardware.
