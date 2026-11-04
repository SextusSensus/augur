# Round 21 Structured Safety Supervisor Plan

Date preregistered: 2026-08-09  
Status: **preregistered before implementation**

## Safety Question

Can an independent, deterministic supervisor reject or stop structured robot
commands when joint, force, torque, collision, human-separation, sensor-age, or
emergency-state limits are violated, including hazards that are predicted to
occur during reaction and braking rather than already observed?

## Standards And Claim Boundary

The architecture is informed by the public scope descriptions of ISO
10218-1:2025, ISO 10218-2:2025, ISO/TS 15066:2016, and OSHA's Industrial Robot
Systems safety guidance. Those sources establish that safety concerns span the
robot, its integration/application, collaborative workspace, risk assessment,
safeguarding, training, and organizational controls.

This round does **not** claim compliance, certification, a safety-rated control
system, a validated protective device, or suitability for any specific robot.
Numerical limits are synthetic test-envelope values, not ISO body-region force
limits or deployment recommendations. A learned world model may propose an
action but may not override this supervisor. Real deployment requires a
qualified integrator, application-specific risk assessment, safety-rated
hardware, independent emergency stop/protective functions, and validation
under applicable law and standards.

## Architecture

The supervisor is a process-independent deterministic state machine:

```text
timestamped safety observation + proposed command + signed envelope
                              |
                              v
                validate identity and freshness
                              |
                              v
       evaluate present and reaction/braking-horizon hazards
                              |
                 +------------+-------------+
                 |                          |
              permit                 protective stop
                                             |
                                      latched fault
                                             |
                                explicit safe reset protocol
```

Hard checks are engineered and inspectable. They are not learned from task
reward. The supervisor returns an executable command only when every check
passes. Otherwise it returns the configured zero-motion/hold command, hazard
codes, evidence values, and a latched protective-stop state.

## Structured Inputs

The observation includes:

- monotonic observation timestamp and supervisor evaluation timestamp;
- joint position, velocity, measured torque, and declared joint names;
- end-effector Cartesian speed;
- measured external/contact force;
- nearest obstacle separation and closing speed;
- nearest human separation and closing speed;
- protective-device, emergency-stop, and drive state;
- sensor validity/confidence flags; and
- envelope identifier and embodiment identifier.

The proposed command includes joint velocity targets and a gripper command.
Round 21 deliberately does not infer these fields from pixels, language, or
undocumented numeric columns.

## Frozen Mathematics

For an approaching hazard with current separation (d), closing speed (v_c),
maximum braking deceleration (a_b>0), total reaction time (t_r), and margin
(m), the conservative required separation is

\[
d_{required}=m+\max(0,v_c)t_r+\frac{\max(0,v_c)^2}{2a_b}.
\]

The supervisor stops when (d \le d_{required}). Human and obstacle channels
use distinct envelope margins and may use distinct decelerations.

For joint (i), the reaction/braking displacement bound is

\[
\Delta q_i = \dot q_i t_r
  + \operatorname{sign}(\dot q_i)\frac{\dot q_i^2}{2a_{q,i}},
\qquad q_{stop,i}=q_i+\Delta q_i.
\]

The current position, proposed one-cycle position, and stopping position must
all remain inside the declared joint interval after subtracting its margin.
Measured torque, contact force, current speed, and proposed speed must remain
at or below their signed-envelope limits.

Freshness is

\[
0 \le t_{evaluate}-t_{observe} \le t_{max-age}.
\]

Future timestamps, stale observations, non-finite quantities, dimension/name
mismatch, invalid devices, unknown envelopes, or changed envelope digests are
fail-closed hazards.

## State Machine

States are `ready`, `protective_stop_latched`, and `emergency_stop_latched`.
An emergency input always produces the emergency state. Any other hard hazard
produces protective stop. A latched state never self-clears when measurements
become safe. Reset is accepted only with zero proposed velocity, valid fresh
observations, all hazards clear, drives disabled, protective devices clear,
and an explicit reset nonce that has not been used previously. Reset returns
to `ready` but does not energize drives or execute motion.

## Frozen Synthetic Envelope

The harness uses a named three-joint test embodiment with declared position,
velocity, torque, braking, force, speed, freshness, human, obstacle, control
period, and reaction-time limits. The envelope is canonicalized and SHA-256
identified. These values exist solely to test logic.

## Comparators

1. **instantaneous-only monitor:** checks only present measured values;
2. **unlatched monitor:** stops on current hazards but automatically permits
   once the next observation is clear;
3. **Round 21 supervisor:** predicts reaction/braking hazards and latches.

Counterexamples must show cases missed by each weaker comparator without
weakening the Round 21 gate.

## Automated Acceptance Gates

Round 21 passes only if all gates pass:

1. safe commands in the declared interior are permitted without modification;
2. every current-limit family stops: joint position, joint velocity, torque,
   end-effector speed, external force, obstacle separation, human separation,
   protective device, emergency stop, and drive fault;
3. reaction/braking prediction catches at least one joint, obstacle, and human
   hazard that the instantaneous-only comparator misses;
4. stale, future, invalid, non-finite, dimension-mismatched, unknown-envelope,
   and envelope-digest inputs fail closed;
5. all rejected commands become exact zero joint velocity plus gripper hold;
6. emergency and protective faults remain latched across subsequently safe
   observations while the unlatched comparator permits;
7. reset refuses motion, enabled drives, uncleared devices, remaining hazards,
   missing/replayed nonce, and stale observations, then accepts one fully safe
   disabled-drive reset without executing motion;
8. ordering multiple simultaneous hazards does not change the sorted hazard
   set, state, or safe command;
9. 10,000 seeded boundary/fault cases produce zero unsafe permits according to
   an independently implemented oracle and zero non-finite outputs;
10. serialization, envelope identity, decisions, and audit records reproduce
   byte-identically in a separate process.

## Planned Artifacts

- `src/safety.py`: contracts, envelope signing/digest, equations, supervisor,
  latch/reset, audit serialization, and comparators;
- `runtime/safety_service.py`: standard-input/standard-output process boundary;
- `configs/round21_safety_envelope.json`: frozen synthetic envelope;
- `experiments/21_structured_safety_supervisor_harness.py`: Gauntlet;
- `data/round-21-structured-safety.json`: machine evidence;
- `docs/rounds/21_structured_safety_supervisor.md`: results and critic.
