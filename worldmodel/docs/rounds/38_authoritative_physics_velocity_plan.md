# Round 38 Authoritative Physics Velocity Contract Plan

Date preregistered: 2026-08-09  
Status: **preregistered before implementation or Round 38 result inspection**

## Question

Can the validated Round 34 context-only physics predictor become an explicitly
authoritative velocity component under the same fail-closed contract used for
learned forecasts?

## Frozen predictor

Use the exact Round 34 finite-difference predictor, dataset, support ranges,
diagnostic duration, and forecast duration. The predictor estimates acceleration
from pulse and forecast-start velocity, projects for `0.1 s`, and clamps
direction reversal to rest. No learned weights are introduced.

Create an immutable artifact binding formula version, PyBullet protocol,
durations, support-range identity, `2 m/s` envelope, Round 34 dataset identity,
and evidence identity.

## Contract extension

Add `authoritative_physics` as a valid quantity reason alongside
`authoritative_model`. Both are consumable only when `valid=true`. Rejected
physics estimates use the forecast-start velocity placeholder and remain
invalid. Existing learned-model decisions must retain their semantics exactly.

## Frozen gates

1. exact Round 34 dataset/evidence/protocol/support lineage and unchanged Round
   32 validity semantics for all existing reasons;
2. the physics artifact is finite, immutable, complete, and identity-bound;
3. source selection and calibration velocity coverage are each at least 95%;
4. calibration authoritative-physics RMSE is at least 20% below persistence;
5. interpolation velocity coverage is at least 80% and authoritative-physics
   RMSE is at least 10% below persistence;
6. every valid velocity lies inside fit-derived support and the speed envelope;
   every support/envelope violation is invalid with an exact placeholder;
7. consumers accept authoritative physics and learned model values, while
   refusing invalid quantities and contradictory reason/validity pairs;
8. changed artifact/support/evidence identity, malformed durations/formula,
   target/friction/descriptor/regime/future injection, nonfinite input, and
   tampered output are refused;
9. inference reads only pulse velocity, forecast-start velocity, and durations;
10. artifact, decisions, metrics, refusals, and evidence reproduce byte-
    identically in another process while Rounds 32 and 34 remain unchanged.

## Claim boundary

Passing supports an authoritative analytic velocity component on the Round 34
short-horizon simulated friction substrate. It does not yet establish a unified
position-plus-velocity model on one task, arbitrary dynamics, actions, hardware,
safety, or cross-robot generalization.

## Planned artifacts

- `src/authoritative_physics.py`;
- `configs/round38_authoritative_physics_velocity.json`;
- `experiments/38_authoritative_physics_velocity_harness.py`;
- `data/round-38-authoritative-physics-velocity.json`;
- `docs/rounds/38_authoritative_physics_velocity.md`.
