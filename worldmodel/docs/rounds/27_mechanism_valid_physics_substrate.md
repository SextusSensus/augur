# Round 27 Mechanism-Valid Physics Substrate Audit

Date: 2026-08-09

## Decision

Frozen automated result: **8/10 — FAIL**  
Mechanisms accepted for a newly preregistered learning experiment:
**friction, compliance, geometry, latency, and actuator gain**  
Mechanisms excluded: **mass and linear damping**  
Learned-model claim: **none**  
Project completion: **false**

## Substrate

A separate process-isolated PyBullet research bridge now provides gravity,
plane support, persistent object velocity, dynamic box contact, kinematic
pusher motion, friction, compliance, damping, latency, and actuator gain. Every
structured response includes position, velocity, angular velocity, contact
onset, force, impulse, penetration, realized command displacement, and kinetic
energy. The existing deployment bridge is unchanged by this substrate.

The audit generates 450 trials: 30 matched seeds across 15 regimes. Each trial
settles, approaches, executes a contact pulse, and coasts. No model is trained.

## Mechanism Effects

All endpoint effects exceed `1e-4 m` in 30/30 matched trials.

| Contrast | Mean paired endpoint effect | Frozen direction | Result |
| --- | ---: | --- | --- |
| mass | 0.00402 m | high mass lowers pulse/post-pulse speed | **fail** |
| friction | 0.27546 m | high friction lowers coast displacement and terminal speed | pass |
| compliance | 0.02869 m | low stiffness lowers peak force and increases penetration | pass |
| damping | 0.00302 m | high damping lowers terminal speed | **fail** |
| geometry | 0.02733 m | larger object contacts no later | pass |
| latency | 0.09676 m | latency lowers realized pusher displacement | pass |
| actuator gain | 0.22948 m | high gain increases realized pusher displacement | pass |

### Accepted Directional Evidence

- Friction: coast displacement falls from `0.29412 m` to `0.01900 m`; terminal
  speed falls from `0.19036 m/s` to approximately zero.
- Compliance: low stiffness produces `5.18 N` peak force and `0.03064 m`
  penetration versus `22.73 N` and `0.00470 m` at high stiffness.
- Geometry: mean contact onset moves from physics step `202` for the small box
  to step `194` for the large box.
- Latency: pulse pusher displacement falls from `0.16005 m` to `0.10003 m`.
- Gain: pulse pusher displacement increases from `0.11204 m` to `0.20006 m`.

### Failed Directional Evidence

Mass is now dynamically expressed through endpoint, force, impulse, penetration,
and energy, but the kinematic pusher nearly imposes object pulse velocity:
`0.795010 m/s` at low mass versus `0.795040 m/s` at high mass. The frozen
lower-speed hypothesis fails. A force-controlled rather than position-controlled
excitation is required for a clean mass-identification experiment.

High damping reduces coast displacement from `0.05726 m` to `0.05446 m`, but
terminal speeds are already dominated by support friction and numerical settling:
`5.30e-6 m/s` low versus `1.37e-5 m/s` high. Because the preregistered endpoint
was terminal speed, the damping direction gate fails. A shorter fixed coast
measurement or low-friction damping protocol must be separately preregistered.

Neither gate is changed after inspection. Mass and damping are excluded from
the next training dataset claim.

## Trace Integrity

- 450/450 pulse trials have positive contact impulse.
- All non-contact phases report exactly zero pusher/object force and impulse.
- No non-finite or negative physics telemetry occurs.
- No workspace escape, solver failure, or energy explosion occurs.
- All 17 malformed protocol cases are refused.
- The complete 450-trial dataset reproduces byte-identically locally and in a
  child process.

Core SHA-256:
`a9ccb4167aa2b63899eb040349db8691978625c140b374a294653abfa91b87b7`.
Evidence SHA-256:
`8b764dddc52d166774a72d9e4a031365e33c0cf60fe9feb3d1042634838fe26f`.
Round 26 evidence remains byte-identical.

## Critic and Claim Boundary

Round 27 is not a world-model result. It validates five simulation mechanisms
for a future controlled learning experiment and falsifies two measurement
protocols. PyBullet contact stiffness and force are solver quantities, not
calibrated hardware measurements. The pusher remains kinematic, the object is a
single planar box, and no sensor corruption or real dynamics are present.

The complete substrate claim fails 8/10. Only friction, compliance, geometry,
latency, and gain may enter the next learning hypothesis without a new substrate
audit. No learned physical reasoning, causal discovery, sim-to-real, robot, or
safety claim is accepted.

## Next Direction

Preregister a context-identification experiment using only the five accepted
mechanisms. Train on interior parameter values, hold out exterior and composite
regimes, and require observed probe history to beat context ablation. Preserve
force, impulse, velocity, and contact state in the model representation.

Mass requires a separate force-controlled excitation audit. Damping requires a
separate low-friction/short-coast audit. Neither should be smuggled into the
accepted dataset.

## Artifacts

- `simulators/pybullet_mechanism_bridge.py`
- `src/mechanism_substrate.py`
- `configs/round27_mechanism_substrate.json`
- `experiments/27_mechanism_substrate_harness.py`
- `data/round-27-mechanism-substrate.json`
- `docs/rounds/27_mechanism_valid_physics_substrate_plan.md`
