# Round 27 Mechanism-Valid Physics Substrate Audit Plan

Date preregistered: 2026-08-09  
Status: **preregistered before implementation or mechanism-result inspection**

## Purpose

Build and independently audit a structured physics substrate in which mass,
friction, contact compliance, damping, geometry, actuation gain, and latency
actually affect measured state transitions. No model is trained in this round.

Round 26 failed because its quasi-static deployment bridge intentionally erased
momentum and provided no supporting normal force. Round 27 must establish the
physical experiment before learning from it.

## Independent Simulator Contract

Create a new process-isolated PyBullet bridge; do not repurpose the existing
deployment bridge. The new bridge uses:

- gravity of `9.81 m/s^2`;
- a static horizontal support plane;
- a dynamic box object with declared mass, size, lateral friction, restitution,
  linear/angular damping, contact stiffness, and contact damping;
- a kinematic planar pusher with declared radius;
- 240 Hz fixed physics steps and deterministic solver settings;
- persistent object linear/angular velocity across steps;
- command latency expressed in integer physics substeps; and
- actuator gain applied to the commanded pusher velocity.

Each structured step response must include:

- robot and object position in metres;
- object linear velocity in metres per second;
- object angular velocity in radians per second;
- whether contact occurred;
- peak normal contact force in newtons;
- integrated normal impulse in newton-seconds;
- commanded and realized robot displacement;
- kinetic energy in joules;
- simulation time and fixed-step count; and
- engine/API identity.

The bridge must reject missing, non-finite, dimensionally invalid, or out-of-
range parameters. No image renderer, camera, depth, point cloud, or generated
scene is used.

## Matched Trial Protocol

Thirty deterministic seeds define matched initial lateral offsets and command
sequences. Every mechanism regime receives the exact same initial state and
commands for a given seed:

1. settle on the support plane;
2. approach without contact;
3. deliver a fixed-duration contact pulse; and
4. coast with zero pusher command so friction and damping can act.

Record the full state/force trace. Mechanism effects are paired against the
nominal trace for the same seed.

## Frozen Regimes and Directional Hypotheses

Nominal parameters are mass `0.22 kg`, friction `0.55`, contact stiffness
`10,000 N/m`, contact damping `50 N s/m`, linear damping `0.04`, object side
`0.08 m`, pusher radius `0.035 m`, zero latency, and gain `1.0`.

Matched contrasts:

| Mechanism | Low regime | High regime | Frozen physical expectation |
| --- | ---: | ---: | --- |
| mass | `0.10 kg` | `0.50 kg` | high mass has lower peak/post-pulse speed under the same kinematic contact pulse |
| friction | `0.10` | `1.10` | high friction has lower coast displacement and terminal speed |
| compliance | `1,500 N/m` | `40,000 N/m` | low stiffness has lower peak force and greater contact penetration |
| linear damping | `0.01` | `0.35` | high damping has lower coast terminal speed |
| object side | `0.06 m` | `0.11 m` | larger geometry contacts earlier under the same approach |
| latency | `0` | `18` substeps | latency reduces realized pusher displacement during a fixed command window |
| actuator gain | `0.70` | `1.25` | high gain increases realized pusher displacement |

The compliance audit also records impulse and endpoint behavior without freezing
their direction because solver contact regularization can redistribute force
over time.

## Metrics

For every regime and paired contrast report:

- fraction of trials with object endpoint effect above `1e-4 m`;
- mean and maximum endpoint effect;
- contact-onset substep;
- peak object speed and post-pulse speed;
- coast displacement and terminal speed;
- peak normal force and integrated impulse;
- maximum contact penetration estimate;
- maximum kinetic energy and non-finite/explosion count; and
- exact replay difference.

Use paired bootstrap confidence intervals only as descriptive evidence; the
frozen deterministic gates below remain authoritative.

## Frozen Acceptance Gates

Round 27 passes only if all gates pass:

1. protocol/schema/unit validation, gravity, plane support, persistent velocity,
   and 240 Hz configuration are externally observable and exact;
2. all 30 seeds produce finite bounded traces for every regime with zero unsafe
   workspace escape, solver failure, or energy explosion;
3. mass, friction, compliance, damping, geometry, latency, and gain each produce
   endpoint or declared mechanism-specific effects above threshold in at least
   80% of matched trials;
4. high mass lowers mean peak or post-pulse object speed relative to low mass;
5. high friction lowers mean coast displacement and terminal speed relative to
   low friction;
6. low stiffness lowers mean peak normal force and increases mean maximum
   penetration relative to high stiffness;
7. high damping lowers mean terminal speed, latency lowers realized pusher
   displacement, high gain increases it, and larger geometry contacts no later;
8. contact traces have nonnegative finite force/impulse, non-contact traces have
   zero force/impulse, and positive impulse occurs in at least 95% of pulse
   trials;
9. missing fields, negative/zero mass or size, invalid friction/restitution/
   damping/stiffness/contact damping, invalid latency/gain, non-finite command,
   excessive speed/duration, step-before-init, malformed JSON, and unknown
   operation are refused without emitting a valid physics target;
10. complete matched traces and summary evidence reproduce byte-identically in
    a separate process, while the Round 26 evidence remains unchanged.

No gate may be relaxed after inspecting a mechanism. A failed mechanism is
excluded from later training claims until the substrate is corrected and a new
audit is preregistered.

## Claim Boundary

Passing supports a controlled structured simulation substrate for later
mechanism-identification research. It does not support a learned world model,
real physical accuracy, causal discovery, sim-to-real transfer, robot control,
or safety certification. PyBullet solver behavior remains simulation evidence.

## Planned Artifacts

- `simulators/pybullet_mechanism_bridge.py`;
- `src/mechanism_substrate.py`;
- `configs/round27_mechanism_substrate.json`;
- `experiments/27_mechanism_substrate_harness.py`;
- `data/round-27-mechanism-substrate.json`; and
- `docs/rounds/27_mechanism_valid_physics_substrate.md`.
