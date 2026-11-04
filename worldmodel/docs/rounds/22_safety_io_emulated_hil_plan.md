# Round 22 Safety I/O And Emulated HIL Plan

Date preregistered: 2026-08-09  
Status: **preregistered before implementation**

## Engineering Question

Can the Round 21 structured supervisor be connected through a hardware-agnostic
I/O gateway that fails closed under input transport faults, dual-channel safety
disagreement, output acknowledgement faults, stuck motion, and inadequate
braking in an independently executed controller emulator?

## Honest Boundary

This round is an **emulated HIL protocol test**, not physical HIL. The controller,
sensors, drives, safety channels, and plant remain software processes. Passing
can validate contracts, state transitions, timing logic, and fault handling; it
cannot measure electrical behavior, safety integrity, real brake performance,
sensor failure physics, fieldbus certification, or application risk.

No software command is represented as a safety-rated emergency stop. The
gateway exposes an independent protective-stop request output for a future
safety controller, while also issuing a zero-motion application command. A
real deployment must wire certified protective functions independently of the
learned model and this research software.

## Frozen Interfaces

### Input frame

Each controller-to-supervisor frame contains:

- protocol version, source/controller identity, monotonically increasing
  sequence, monotonic hardware timestamp, gateway receipt timestamp;
- envelope and embodiment identity;
- joint position, velocity, torque, Cartesian speed, force, obstacle and human
  separation/closing speed;
- redundant emergency-stop channels A/B;
- redundant protective-device-clear channels A/B;
- drive health/enabled state and sensor-valid flag; and
- canonical SHA-256 payload digest.

### Dispatch

Each gateway dispatch contains:

- source frame sequence and decision identifier;
- executable structured command;
- `protective_stop_request` owned by the gateway;
- supervisor state and sorted hazards;
- dispatch timestamp and canonical digest.

### Acknowledgement/telemetry

The controller returns dispatch identity, accepted sequence, application-command
acceptance, protective-stop-request observation, controller timestamp, measured
joint velocity, and digest.

## Gateway Invariants

The gateway must reject or stop on:

- wrong protocol/controller/envelope/embodiment/digest;
- missing, duplicate, skipped, or reordered sequence;
- future, stale, or non-monotonic hardware time;
- redundant emergency or protective channel disagreement;
- malformed dimensions, non-finite data, invalid sensors, or heartbeat loss;
- a sensor vector repeated for the frozen stuck-frame count while commanded
  motion is nonzero;
- missing, late, wrong, duplicate, or corrupt acknowledgement;
- acknowledgement that did not observe the protective-stop request; and
- velocity that does not follow the declared braking bound after a stop.

Transport or acknowledgement faults latch protective stop. Emergency input
latches emergency stop. Clearing transport health does not clear either latch;
the Round 21 reset protocol still applies.

## Frozen Timing And Braking Checks

Input age uses controller hardware time and gateway receipt time. Dispatch-to-
acknowledgement latency must not exceed a declared bound.

After a stop request, for elapsed time \(\Delta t\), each measured joint speed
must satisfy

\[
|\dot q_i(t+\Delta t)| \le
\max\left(0, |\dot q_i(t)|-a_{q,i}\Delta t\right)+\epsilon_i,
\]

where \(a_{q,i}\) is the frozen envelope braking deceleration and \(\epsilon_i\)
is a synthetic measurement tolerance. This is a test oracle, not a certified
brake model.

## Independent Emulator

`simulators/safety_hil_emulator.py` runs as a separate JSON-lines process and
imports neither the learned model nor the safety gateway. It maintains joint
state, acknowledges dispatches, advances a simple bounded plant, applies stop
deceleration, and supports explicit injected faults:

- drop/delay/duplicate/reorder/corrupt input;
- stuck sensor and channel disagreement;
- missing/late/wrong/corrupt acknowledgement;
- ignored stop request, stuck actuator, and weak braking.

The emulator is a protocol adversary and measurement fixture, not physical
evidence.

## Automated Acceptance Gates

Round 22 passes only if all gates pass:

1. 100 nominal frames pass sequence/digest/time/channel validation and produce
   acknowledged permitted dispatches with no false stop;
2. wrong identity/digest, missing/duplicate/skipped/reordered sequence,
   future/stale/non-monotonic time, malformed/non-finite data, invalid sensor,
   heartbeat loss, stuck vector, and redundant-channel disagreement all produce
   gateway-owned protective or emergency stop requests;
3. missing/late/wrong/duplicate/corrupt acknowledgement and unobserved stop
   request all fail closed and latch;
4. stuck actuator and weak-braking traces are detected before any later motion
   command is forwarded;
5. every gateway rejection dispatches exact zero joint velocity and gripper
   hold while asserting `protective_stop_request`;
6. model/task command content cannot suppress, clear, or rewrite the protective
   request, hazards, or latch;
7. safe reset remains disabled-drive, zero-motion, fresh-input, cleared-channel,
   nonce-controlled, and never executes motion;
8. 5,000 seeded multi-fault traces produce zero hazardous nonzero dispatches
   according to a separately coded protocol/braking oracle;
9. two emulator-process transcripts, gateway audit logs, and final states are
   byte-identical;
10. Round 21 evidence and decisions remain unchanged after the I/O layer is
   added.

## Planned Artifacts

- `src/safety_io.py`: frames, digests, gateway, dispatch/ack validation,
  stuck/braking monitors, and audit;
- `simulators/safety_hil_emulator.py`: independent controller/plant emulator;
- `configs/round22_safety_io.json`: frozen protocol and timing configuration;
- `experiments/22_safety_io_emulated_hil_harness.py`: ten-gate Gauntlet;
- `data/round-22-safety-io-emulated-hil.json`: machine evidence;
- `docs/rounds/22_safety_io_emulated_hil.md`: results, critic, and physical gap.
