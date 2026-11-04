# Round 30 Quantity-Specific Forecast Authority Plan

Date preregistered: 2026-08-09  
Status: **preregistered before implementation or Round 30 result inspection**

## Question

Can forecast authority be granted independently by physical quantity so that a
useful learned position estimate is not allowed to authorize an inadequately
validated velocity estimate?

Round 30 keeps the exact Round 28 model, dataset, and Round 29 physical envelope.
It does not retrain model weights.

## Source-Only Authority Rule

For each quantity group—planar position and planar velocity—compare raw model
RMSE with persistence RMSE on the 40 source calibration episodes. Learned
authority is granted only when:

\[
\mathrm{RMSE}_{model} \le 0.90\,\mathrm{RMSE}_{persistence}.
\]

The 10% margin is frozen before held-out decisions. A group that fails receives
`fallback_insufficient_validation` for every episode, regardless of whether a
held-out target would favor the model.

Based on already recorded Round 29 source evidence, position clears this margin
and velocity does not. This is declared before implementation; held-out results
do not set or revise authority.

## Reduced Source-Support Representation

Replace raw 95-dimensional design leverage with twelve dimensionally meaningful
diagnostic summaries computed from past context only:

1. mean and maximum realized/commanded pusher displacement ratio;
2. final diagnostic object speed;
3. maximum diagnostic object speed;
4. number of contact phases;
5. earliest contact onset;
6. total contact substeps;
7. maximum peak normal force;
8. total normal impulse;
9. maximum penetration;
10. maximum kinetic energy; and
11. forecast-start robot/object separation.

The list contains twelve values because the displacement ratio contributes two.
Compute source-selection mean and standard deviation with a `1e-9` scale floor.
Support score is the maximum absolute standardized coordinate. Its threshold is
the source-selection finite-sample 99th percentile with `method="higher"`.

No target, descriptor, held-out episode, or future telemetry enters this score.

## Per-Quantity Decision

Position decision order:

1. refuse malformed input/model/support artifacts;
2. abstain on workspace or displacement envelope violation;
3. abstain when reduced support score exceeds threshold;
4. otherwise dispatch learned position if source authority was granted;
5. otherwise return persistence position.

Velocity follows the same physical/support checks but can dispatch learned
velocity only if its separate source authority flag is true. Otherwise it
returns persistence velocity with `fallback_insufficient_validation`.

The combined state output records separate position and velocity statuses,
reasons, model identity, authority evidence, support score, raw values, and
fallback values. A fallback quantity must exactly equal persistence.

## Frozen Acceptance Gates

Round 30 passes only if all gates pass:

1. exact Round 28/29 model, dataset, raw metrics, and physical envelope lineage;
2. source-only authority calculation grants position and denies velocity using
   the frozen 10% margin, before held-out scoring;
3. reduced support features are finite, dimensionally declared, source-only,
   deterministic, and have no future/descriptor reads;
4. zero implausible learned position or velocity reaches its corresponding
   dispatched status; every fallback quantity exactly equals persistence;
5. combined held-out position RMSE is at least 20% below persistence and
   velocity RMSE is exactly equal to persistence within `1e-12 m/s`;
6. on held-out episodes with learned position dispatched, position RMSE is at
   least 20% below same-subset persistence;
7. source-calibration learned-position fallback rate is at most 5%, position
   RMSE is no worse than raw context, and velocity equals persistence exactly;
8. reduced support score has AUROC at least 0.80 for the worst raw-position-
   error quintile, and every raw catastrophic position case is physically or
   support-abstained;
9. target/descriptor injection, non-finite or negative support artifacts,
   missing context/commands, invalid authority evidence, changed model, unknown
   quantity/status, fallback mismatch, invalid envelope, and mismatched horizon
   are refused;
10. authority evidence, support artifacts, per-quantity decisions, metrics,
    refusals, and output reproduce byte-identically in a separate process while
    Rounds 28 and 29 evidence remain unchanged.

## Claim Boundary

Passing supports quantity-specific fail-closed forecast authority in one
simulated benchmark. It does not validate the underlying velocity model,
guarantee position accuracy, establish calibrated OOD probability, authorize
robot action, or prove hardware safety. Persistence velocity is bounded but not
necessarily accurate under real motion.

## Planned Artifacts

- `src/quantity_authority.py`;
- `configs/round30_quantity_authority.json`;
- `experiments/30_quantity_authority_harness.py`;
- `data/round-30-quantity-authority.json`; and
- `docs/rounds/30_quantity_specific_authority.md`.
