# Round 37 Observable-Region Conditional Velocity Authority Plan

Date preregistered: 2026-08-09  
Status: **preregistered before implementation or Round 37 result inspection**

## Question

Can the frozen Round 36 robust residual model earn learned velocity authority
only in observable dynamical regions where source evidence proves it improves
on physics?

## Frozen inputs

Use the exact Round 34 dataset, Round 34 support ranges, Round 36 checkpoint,
and `2 m/s` speed envelope. Do not retrain weights or change ridge/blend.

Define observed deceleration magnitude from pre-forecast telemetry as
`||(v_0 - v_pulse) / dt||`. On source fit only, create five bins from quantile
edges `[0, .2, .4, .6, .8, 1]`. Make outer edges inclusive and serialize the
finite edges. No friction label or target defines a bin.

On source calibration only, authorize a bin when it contains at least five
episodes and the frozen hybrid RMSE is at least 10% below the physics baseline
within that bin. Bins that fail remain unauthorized without merging or tuning.

## Dispatch

Learned velocity is valid only if the episode is inside Round 34 support, inside
the speed envelope, and its observed-deceleration bin is authorized. Otherwise
the value is the physics placeholder with explicit invalidity, which the Round
32 consumer accessor must refuse.

## Frozen gates

1. exact Round 34-36 dataset, support, checkpoint, evidence, and identity
   lineage; no weight or threshold changes;
2. five ordered bins are derived from source-fit deceleration only and cover
   every finite source-fit value exactly once;
3. regional authority uses source calibration only, follows the frozen minimum
   count and 10% rule exactly, and authorizes at least one but not all bins;
4. calibration learned-valid coverage is at least 20%;
5. calibration valid hybrid RMSE is at least 10% below same-subset physics and
   at least 20% below persistence;
6. untouched interpolation learned-valid coverage is at least 20%, valid hybrid
   RMSE is no worse than same-subset physics, and the combined hybrid-or-physics
   output is no worse than physics over all interpolation episodes;
7. support/speed/bin rejection, exact physics placeholders, identity binding,
   and consumer enforcement all hold;
8. malformed bins, overlapping/reversed edges, inconsistent authority flags,
   insufficient counts, target/friction/descriptor/future injection, changed
   model, tampered validity, and invalid consumers are refused;
9. inference reads only pre-forecast observable telemetry and no target,
   friction, descriptor, regime, or future value;
10. artifact, decisions, metrics, refusals, and evidence reproduce byte-
    identically in another process while Rounds 34-36 remain unchanged.

## Claim boundary

Passing supports conditional learned velocity authority over declared observable
dynamical regions in the Round 34 short-horizon simulation. It does not support
global velocity authority, arbitrary mechanisms, actions, hardware, safety, or
cross-robot generalization.

## Planned artifacts

- `src/conditional_velocity.py`;
- `configs/round37_conditional_velocity_authority.json`;
- `experiments/37_conditional_velocity_authority_harness.py`;
- `data/round-37-conditional-velocity-authority.json`;
- `docs/rounds/37_conditional_velocity_authority.md`.
