# Round 09 Probabilistic Multi-Step Dynamics And Belief

Date: 2026-08-08

## Decision

Round result: **7/7 PASS**  
Accepted boundary: **synthetic planar multi-step prediction, calibrated
uncertainty, controlled action shift, and structured belief behavior**  
Project completion: **false**

## Hypothesis

Episode-bootstrap residual models, validation-only conformal scaling, and an
explicit structured belief filter can turn the Round 08 one-step predictor into
useful bounded-horizon predictions whose uncertainty changes execution behavior.

## Probabilistic Model

Nine residual models are fitted to stratified episode-bootstrap samples from
the training split. For an input \((s_t,a_t)\), their predictions provide the
ensemble mean and epistemic spread. Task-specific process floors represent
unresolved one-step error:

\[
\sigma_h = \sqrt{\sigma^2_{ensemble,h}+h\sigma^2_{process,task}}.
\]

A conformal multiplier \(q=4.788709\) is selected using validation rollouts
only. The radial interval is

\[
R_h=q\sigma_h\max\left(1,
\frac{d_{shift}(\phi_t)}{\tau_{shift}}\right).
\]

The shift score is shrinkage-regularized Mahalanobis distance in the 16-feature
training space. The final ensemble has 306 learned parameters.

## Multi-Step Protocol

Each ensemble member is rolled forward autoregressively. Predicted state—not
ground truth—is fed into the next action-conditioned transition. For push, the
controlled object's motion is learned while the robot's commanded planar
motion is propagated analytically. Persistence and analytical baselines receive
the identical open-loop test action sequences.

## Frozen Test Results

| Model | All-horizon RMSE |
| --- | ---: |
| Persistence | 0.332658 m |
| Analytical open-loop prior | 0.128560 m |
| Learned ensemble mean | **0.069110 m** |

The learned/analytical error ratio is 0.5376. With a predefined useful-error
limit of 0.03 m, the useful learned horizon is six steps.

| Horizon | Learned RMSE | Mean interval radius | Coverage |
| ---: | ---: | ---: | ---: |
| 1 | 0.004258 m | 0.014335 m | 100% |
| 6 | 0.028826 m | 0.055774 m | 100% |
| 12 | 0.151129 m | 0.196904 m | 75% |

Error compounds materially after horizon six. This failure boundary is part of
the result and constrains future planner horizons.

## Calibration

- Validation conformal target: 95%, chosen conservatively because calibration
  contains only six episodes.
- Operational test target: 90%.
- Test empirical coverage: 89.583%.
- Absolute coverage error: 0.417 percentage points.
- Overall mean test interval radius: 0.069784 m.

Overall calibration is close to target, but horizon-12 coverage is only 75%.
The system must therefore replan within the demonstrated horizon and must not
treat long-horizon intervals as certified safety bounds.

## Controlled Distribution Shift

Multiplying action velocity by four creates a declared covariate shift outside
the training action range:

| Metric | Result |
| --- | ---: |
| AUROC | 0.998264 |
| In-distribution false-positive rate | 0.000000 |
| Shift true-positive rate | 0.979167 |
| Mean uncertainty-radius inflation | 3.105x |

Shift detection changes the intended runtime decision to hold/review rather
than automatic execution. This is one controlled action shift, not broad OOD
proof.

## Structured Belief Decisions

| Observation condition | Status | Disposition | May execute |
| --- | --- | --- | --- |
| complete/exact | allowed | execute | yes |
| noisy | uncertain | execute cautiously | yes |
| missing, no history | blocked | request observation | no |
| missing, history available | uncertain | hold and reobserve | no |
| observation conflicts with predictive history | uncertain | stop and reconcile | no |

The filter uses current structured observations, learned one-step history, and
explicit innovation checks. It never silently replaces missing state with
ground truth.

## Artifacts

- ensemble and rollout implementation: `src/probabilistic.py`,
- belief implementation: `src/belief.py`,
- configuration: `configs/round09_probabilistic.json`,
- harness: `experiments/09_probabilistic_rollout_harness.py`,
- checkpoint: `checkpoints/round-09-ensemble-v0_1.json`,
- machine evidence: `data/round-09-probabilistic-rollout.json`.

The checkpoint is 42,810 bytes, retains all nine member parameters, detector
statistics, process scales, conformal multiplier, split lineage, and training
configuration. Reloaded predictions and repeated training are identical.

## Critic Note

The ensemble quantifies resampling sensitivity, not all epistemic uncertainty.
The process floor is empirical and task-specific. Calibration uses few episodes
from the same generator family. The action shift is obvious and axis-aligned;
subtle dynamics shift remains untested. Belief filtering is engineered rather
than learned and uses structured observations, not raw sensors. Long-horizon
push errors compound sharply and coverage is weak at horizon 12.

This round does not prove robust uncertainty under real distribution shift,
learned perception, cross-embodiment transfer, safe hardware execution, or
general physical reasoning.

## Next Required Proof

Round 10 must use the learned probabilistic dynamics for receding-horizon action
proposal and planning. It must compare against reactive, random, and analytical
planners; constrain planning to supported horizons; reject shifted/unsafe
candidates; and demonstrate closed-loop replanning on held-out episodes.
