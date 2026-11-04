# Round 638 Counterfactual and Long-Horizon Benchmark Plan

Status: preregistered before implementation  
Date: 2026-08-18  
Repository training execution: forbidden  
Repository hardware dispatch: forbidden  
Physical execution authority: false

## Scientific question

Can the system evaluate whether a body-conditioned dynamics model predicts the effect
of an intervention, rather than merely correlating observations, and whether its
uncertainty and physical error remain meaningful across recurrent horizons?

Round 637 proved that blind one-step evaluation can be collected without target
leakage. It also proved that `counterfactual` and `long_horizon` are missing metric
families. Round 638 builds the benchmark and evaluator needed for those families. Its
development fixtures test protocol behavior only; they are not trained-model or
external-evaluation evidence.

## Mathematical objects

For a common pre-intervention state/history `h`, paired actions `a` and `a'` define a
counterfactual effect at horizon `k`:

`Delta_k = y_k(do(a)) - y_k(do(a'))`.

The primary effect error is `||Delta_hat_k - Delta_k||_W`. Long-horizon quality is
measured per horizon and by a preregistered discounted aggregate, while event
probabilities use proper scores and constraint violations remain separate. No
single-step average may hide a failed required horizon or stratum.

## Frozen gates

1. **Causal episode manifest:** freeze complete paired interventions, shared-history
   receipts, embodiment/stratum coverage, disjoint lifecycle roles, horizons, and
   hidden target commitments.
2. **Blind trajectory commitment:** commit one recurrent state/event/uncertainty
   trajectory per case and required horizon before target opening.
3. **Controlled trajectory opening:** authenticate all hidden factual and paired
   counterfactual trajectories after commitment.
4. **Counterfactual effect metrics:** independently recompute signed effect vectors,
   weighted effect error, direction agreement, and event-effect proper scores.
5. **Long-horizon metrics:** independently recompute per-horizon state, orientation,
   event, constraint, drift, and discounted aggregate measures.
6. **Uncertainty calibration:** test empirical coverage, sharpness, reliability, and
   selective risk separately by horizon and stratum.
7. **Physics consistency:** measure kinematic residuals, energy/passivity residuals,
   contact/event consistency, and constraint violations without conflating them with
   data-fit metrics.
8. **Lifecycle and subgroup verdict:** preserve calibration/test isolation and require
   every embodiment, regime, intervention, and horizon subgroup to meet its declared
   rule or remain explicitly missing.
9. **No-code benchmark workflow:** compile, predict, open, evaluate, and report through
   declarative files without source or mathematical edits.
10. **Packaging and regression:** bind all focused evidence, installed parity, strict
    builds, exact Round 637 preservation, and complete regression.

## Claim boundary

Passing proves a counterfactual/long-horizon evaluation implementation. It does not
prove causal identification from uncontrolled data, model training, external model
quality, real hardware transfer, deployment readiness, safety certification, or
actuation authority.
