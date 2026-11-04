# Round 29 Physically Bounded Prediction and Abstention

Date: 2026-08-09

## Decision

Frozen automated result: **8/10 — FAIL**  
Containment result: **all implausible and catastrophic raw forecasts abstained**  
New accepted runtime claim: **none under the complete frozen gate**  
Project completion: **false**

## Wrapper

The exact failed Round 28 model and 630-episode dataset are reproduced without
retraining. A source-selection 99th-percentile leverage threshold and fixed
position/displacement/velocity envelopes run before dispatch. Failed forecasts
return exact persistence and never expose the rejected raw prediction as output.

The source leverage threshold is `16,403,106`, revealing that the source design
itself is ill-conditioned. Consequently, the combined wrapper makes the same
decisions as the physical-envelope-only comparator: 60 physics abstentions and
zero support-only abstentions.

## Held-Out Results

| System | Position RMSE | Velocity RMSE | Abstained |
| --- | ---: | ---: | ---: |
| raw context model | 43,701.448 m | 28,307.260 m/s | 0/330 |
| leverage-only fallback | 11,625.425 m | 3,066.682 m/s | 30/330 |
| physical-envelope-only | 0.043880 m | 0.040982 m/s | 60/330 |
| combined dispatcher | 0.043880 m | 0.040982 m/s | 60/330 |
| persistence everywhere | 0.080982 m | 0.040966 m/s | 330/330 fallback |

The combined wrapper reduces raw position error by roughly six orders of
magnitude and improves position RMSE 45.8% over persistence. Velocity RMSE is
`1.53e-5 m/s`—about 0.037%—worse than persistence, so the frozen no-worse gate
fails.

## Retained Forecasts

On the 270 dispatched episodes:

- model position RMSE: `0.030455 m`;
- same-subset persistence position RMSE: `0.081176 m`;
- model velocity RMSE: `0.005578 m/s`; and
- same-subset persistence velocity RMSE: `0.005439 m/s`.

Position improves by 62.5%, but velocity worsens by 2.55%. The preregistered
retained-model gate requires velocity to be no worse and therefore fails.

Source calibration abstains on 0/40 episodes and improves position substantially,
so the containment rule has no measured source-distribution abstention cost in
this split.

## Catastrophic and Risk Audit

- 60 raw catastrophic forecasts occur.
- 60/60 are abstained and replaced by exact persistence.
- Zero out-of-workspace, over-`1 m` displacement, over-`2 m/s`, or non-finite
  forecast reaches `model_dispatched`.
- Worst raw-error quintile abstention rate: 90.91%.
- Bottom error quintile abstention rate: 0%.
- Abstention AUROC for worst-quintile raw error: 0.9545.

Leverage alone catches only 30/60 catastrophes. The physical envelope is the
operative containment mechanism. A relative support threshold derived from an
already ill-conditioned model is not a reliable sole guard.

## Refusals and Reproducibility

All thirteen injection, malformed input, model-identity, envelope, status, and
fallback mismatch cases are refused. The complete dataset, threshold, decisions,
and metrics reproduce in a child process. Round 28 evidence remains unchanged.

Core SHA-256:
`0f55e8cf9727f764250fc8a0618b352cc1fdb482d9834255ce74a68290c270ec`.
Evidence SHA-256:
`c2d620e9f92b9abf75735485546088fb35bacf090d7c90186493b8f4bcb1ae23`.

## Critic and Claim Boundary

The wrapper successfully contains catastrophic output but does not prove the
model trustworthy. Persistence is bounded here but can be wrong for a moving
object. The envelope is conservative simulation logic, not a robot-specific
reachable set or certified safety function. Position utility cannot compensate
for a failed velocity contract.

The complete Round 29 claim is not accepted. The evidence supports continued
development of fail-closed dispatch but not deployment, safety, calibrated OOD
probability, or physical-world reliability.

## Next Direction

Separate output authority by predicted quantity. Dispatch position only when it
beats a validated baseline and fall back velocity independently when it does
not. Replace scalar leverage with a well-conditioned source-support measure
computed on a dimensionally reduced context representation. Preregister these
choices before inspecting new results, and retain the zero-implausible-dispatch
invariant as the first gate.

## Artifacts

- `src/bounded_prediction.py`
- `configs/round29_bounded_prediction.json`
- `experiments/29_bounded_prediction_harness.py`
- `data/round-29-bounded-prediction.json`
- `docs/rounds/29_bounded_prediction_abstention_plan.md`
