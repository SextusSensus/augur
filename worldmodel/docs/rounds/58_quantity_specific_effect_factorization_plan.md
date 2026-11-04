# Round 58 Quantity-Specific Effect Factorization Plan

Date preregistered: 2026-08-09  
Status: **preregistered before calibration/unseen inspection**

## Question

Can independent effect gates for position, velocity, contact, and impulse
preserve real action ordering while respecting quantity-specific equivalence?

## Frozen factorization

Use the same matched transition-zero intervention design and frozen model
components as Rounds 56-57. The idle action supplies a reference prediction.
Define independent effect scores:

- position: absolute predicted x-position deviation from idle;
- velocity: absolute predicted x-velocity deviation from idle;
- contact: raw contact probability;
- impulse: absolute predicted unconditional-impulse deviation from idle.

Select each threshold independently using only Round 50 selection paired groups.
For predicted no-effect position/velocity/impulse, emit the corresponding idle
reference. For contact, emit a binary causal event score—`1` for predicted
effect, `0` otherwise—so equivalent contact/noncontact outcomes cannot retain
arbitrary probability separation. Raw calibrated probability remains available
to the dynamics/history model but is not an authorized counterfactual score.

## Candidates and selection

- position thresholds, metres: `[0,0.0025,0.005,0.01,0.015,0.02]`;
- velocity thresholds, metres/second: `[0,0.05,0.1,0.2,0.3,0.4]`;
- contact probability thresholds: `[0.5,0.6,0.7,0.8,0.9,0.95]`;
- impulse thresholds, newton-seconds: `[0,0.01,0.025,0.05,0.1,0.15]`.

For each quantity, select by maximum ordered-pair accuracy, then top-set
accuracy, effect balanced accuracy, lower false-effect rate, smaller tied
separation, then lower threshold. Labels are quantity-specific differences from
the simulator idle outcome above `1e-9`.

## Frozen gates

1. exact Round 50/51/54/55/56/57 lineage and component identities;
2. exact quantity scores, candidate grids, idle reference, labels, and four
   independent source-selection traces;
3. portable adapter contains only identities, four thresholds, reference,
   units, and projection semantics; component weights remain frozen;
4. each quantity has balanced effect accuracy >=0.90 and false-effect rate
   <=0.10 on calibration and unseen friction;
5. position and velocity ordered-pair accuracy >=0.90 and top-set accuracy
   >=0.80 calibration / >=2/3 unseen;
6. contact ordered-pair accuracy, top-set accuracy, and binary causal-score
   AUROC meet the same 0.90/role top thresholds;
7. impulse ordered-pair and top-set accuracy meet the same thresholds;
8. every quantity's tied separation stays within `0.02 m`, `0.30 m/s`, `0.30`,
   and `0.10 N*s`; no-effect projections are exact and outputs finite/bounded;
9. cross-quantity threshold reuse, calibration/test selection, wrong identities/
   units/reference, non-action mutation, target/friction/trace injection,
   nonfinite scores, and unsigned use are refused;
10. adapter, four traces, predictions, metrics, refusals, and evidence reproduce
    byte-identically while upstream artifacts remain unchanged.

## Claim boundary

Passing grants one-step matched quantity-specific counterfactual effect and
outcome-ranking authority. Binary contact causal score is distinct from the raw
calibrated probability used for forecasting. No task preference, multi-step
planner, policy, hardware, or safety authority is granted.

## Planned artifacts

- `src/quantity_effect_adapter.py`;
- `configs/round58_quantity_specific_effect_factorization.json`;
- `checkpoints/round-58-quantity-effect-adapter-v0_1.json`;
- `experiments/58_quantity_specific_effect_factorization_harness.py`;
- `data/round-58-quantity-specific-effect-factorization.json`;
- `docs/rounds/58_quantity_specific_effect_factorization.md`.
