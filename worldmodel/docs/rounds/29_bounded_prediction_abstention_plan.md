# Round 29 Physically Bounded Prediction and Abstention Plan

Date preregistered: 2026-08-09  
Status: **preregistered before implementation or Round 29 result inspection**

## Scientific and Runtime Question

Can a pre-dispatch contract prevent every physically implausible Round 28
forecast, abstain on severe source-support departure, and preserve useful
context predictions by falling back to persistence when the learned output is
not trustworthy?

Round 29 does not retrain or tune the failed Round 28 model. It wraps the exact
selected context checkpoint and exact 630-episode dataset.

## Input and Output Boundary

The dispatcher receives only:

- the strict Round 28 context inference payload;
- the raw context-model prediction;
- standardized-design leverage computed from that payload; and
- fixed physical/runtime limits.

It may return exactly one status:

- `model_dispatched`: raw model forecast passed every check;
- `abstained_support`: leverage exceeded the source-only threshold;
- `abstained_physics`: forecast violated a position, displacement, or velocity
  envelope; or
- `refused_invalid`: input, model, or score was malformed.

Both abstention statuses return persistence—the forecast-start object position
and velocity—as an explicit fallback. They must never return the rejected raw
prediction as executable output.

## Frozen Threshold Construction

No held-out target, feature, error, regime, or descriptor sets a threshold.

- Leverage threshold: finite-sample 99th percentile of leverage on the 40
  source model-selection episodes, using `method="higher"`.
- Absolute workspace position: each predicted coordinate must remain within
  `[-2.0, 2.0] m`, matching the simulator workspace.
- Relative object displacement: predicted final position must be within
  `1.0 m` of forecast-start object position over the 0.8-second horizon.
- Object velocity: predicted planar speed must not exceed `2.0 m/s`.

Physics checks run before support dispatch. A result violating both receives
`abstained_physics`, while the audit records every triggered reason.

These are conservative runtime envelopes, not learned uncertainty intervals or
certified safety limits.

## Comparators

Evaluate on source calibration and all eleven Round 28 held-out regimes:

1. raw Round 28 context model;
2. physical-envelope-only fallback;
3. leverage-only fallback;
4. combined physical-plus-leverage dispatcher; and
5. persistence everywhere.

Report position/velocity RMSE, dispatch/abstention rates, status by regime,
reasons, catastrophic raw cases, retained-only error, fallback-only error, and
coverage of raw-error quantiles.

## Frozen Acceptance Gates

Round 29 passes only if all gates pass:

1. exact Round 28 dataset digest, selected context model bytes/metrics, and
   Round 27 mechanism list reproduce before wrapping;
2. threshold provenance is source-selection only, the strict inference API has
   zero future/descriptor reads, and the wrapper does not alter model weights;
3. zero non-finite, out-of-workspace, over-`1.0 m` displacement, or over-`2.0
   m/s` forecast reaches `model_dispatched` on calibration or held-out data;
4. every raw forecast with position error above `10 m`, displacement above `10
   m`, or speed above `10 m/s` is abstained and replaced by exact persistence;
5. combined-dispatcher held-out position and velocity RMSE are each no worse
   than persistence everywhere;
6. among `model_dispatched` held-out episodes, position RMSE is at least 20%
   below persistence on those exact same episodes, and velocity RMSE is no worse;
7. source-calibration abstention is at most 5%, and source-calibration dispatched
   position RMSE is no worse than raw context RMSE;
8. held-out abstention AUROC for the worst raw-error quintile is at least 0.80,
   and top-error-quintile abstention rate is at least three times bottom-quintile
   abstention rate;
9. future-state or descriptor injection, non-finite input/prediction/leverage,
   negative leverage, missing context/commands, mismatched horizon, invalid
   envelope, changed model weights, unknown status, and fallback mismatch are
   refused;
10. thresholds, per-episode decisions, metrics, refusals, and artifacts reproduce
    byte-identically in a separate process while Round 28 evidence remains
    byte-identical.

## Claim Boundary

Passing supports fail-closed simulated forecast dispatch around one failed model
family. It does not make the underlying model accurate, establish calibrated
OOD probability, guarantee safe robot behavior, validate physical limits for
hardware, or support real-world deployment. Persistence fallback can still be
wrong under motion; it is only the frozen comparator and bounded fallback for
this experiment.

## Planned Artifacts

- `src/bounded_prediction.py`;
- `configs/round29_bounded_prediction.json`;
- `experiments/29_bounded_prediction_harness.py`;
- `data/round-29-bounded-prediction.json`; and
- `docs/rounds/29_bounded_prediction_abstention.md`.
