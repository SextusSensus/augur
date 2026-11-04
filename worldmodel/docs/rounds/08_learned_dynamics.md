# Round 08 Learned One-Step Dynamics

Date: 2026-08-08

## Decision

Round result: **8/8 PASS**  
Accepted boundary: **learned one-step structured-state dynamics in a synthetic planar domain**  
Project completion: **false**

## Hypothesis

A compact learned residual model can correct a misspecified analytical prior
using canonical current-state and action features, without access to the
generator's hidden contact-efficiency parameter.

## Model

The model predicts controlled-entity position as

\[
\hat{x}_{t+1}=x_t+v_t\Delta t+
W^\top\operatorname{norm}(\phi(s_t,a_t))+b.
\]

The first two terms are the analytical kinematic prior. The learned term is
multi-output ridge regression:

\[
\underset{W,b}{\operatorname{argmin}}
\sum_{i\in\mathcal D_{train}}
\lVert r_i-(W^\top\bar\phi_i+b)\rVert_2^2
+\lambda\lVert W\rVert_F^2,
\]

where \(r_i=x_{i,t+1}-(x_{i,t}+v_{i,t}\Delta t)\). The model has 16 normalized
features and 34 learned parameters. Features encode current robot/controlled
positions, typed action velocity and duration, derived displacement, task type,
contact distance, contact state, and physically meaningful interaction terms.

The model is not given `contact_efficiency`, next state, outcome, reward, or
prediction error as an input.

## Data And Selection Protocol

- Training: 26 complete episodes, 308 transitions in the regenerated evidence
  family (exact step count is recorded by the data artifact).
- Validation: 6 complete episodes.
- Test: 4 untouched complete episodes, 48 transitions.
- Candidate ridge strengths: \(0,10^{-6},10^{-4},10^{-2},10^{-1},1\).
- Selection metric: validation position RMSE.
- Selected \(\lambda=10^{-4}\).
- Test was excluded from normalization, fitting, and hyperparameter selection.

## Results

| Split/diagnostic | Learned RMSE | Persistence RMSE | Analytical RMSE |
| --- | ---: | ---: | ---: |
| Frozen test | 0.003628 m | 0.047634 m | 0.027505 m |
| New seed, same distribution | 0.004408 m | 0.049530 m | 0.033767 m |

On frozen test, the learned model uses 7.62% of persistence error and 13.19% of
analytical-prior error. Per-task learned test RMSE is 0.000470 m for reach and
0.005110 m for push. The analytical reach model remains exactly correct; the
learned model's small nonzero reach error is a negative result caused by shared
residual fitting and must not be hidden.

## Causal And Anti-Cheating Pressure

- Shuffling test actions within task raises RMSE from 0.003628 m to 0.021186 m,
  a 5.84x degradation.
- Reversing a push action changes the predicted consequence by more than 1 cm.
- Mutating hidden `contact_efficiency` metadata to an extreme value leaves the
  feature vector exactly unchanged.
- The feature tensorizer does not access execution metadata.
- The checkpoint records its exact feature schema and rejects dataset-lineage
  mismatch.
- Repeated training produces bitwise-identical parameters.

## Artifacts

- implementation: `src/learning.py`,
- configuration: `configs/round08_residual.json`,
- harness: `experiments/08_learned_dynamics_harness.py`,
- checkpoint: `checkpoints/round-08-residual-v0_1.json`,
- machine evidence: `data/round-08-learned-dynamics.json`.

The checkpoint is 4,030 bytes, contains 34 learned parameters, and is bound to
the Round 07 record SHA-256.

## Critic Note

This is genuine parameter fitting and held-out action-conditioned prediction,
but it remains a very small structured regression problem. Contact is binary
and planar, the dynamics distribution is synthetic, the feature design embeds
substantial human physics knowledge, the model predicts one controlled position
for one step, and no uncertainty distribution is learned. The new-seed result
is same-distribution evidence, not out-of-distribution generalization.

This round does not prove broad physical reasoning, raw-environment
understanding, long-horizon prediction, planning with the learned model,
cross-embodiment transfer, sim-to-real performance, or hardware safety.

## Next Required Proof

Round 09 must add multi-step rollout evaluation and an explicit probabilistic
or ensemble uncertainty model. It must measure horizon-dependent error,
calibration, missing/noisy observation behavior, and out-of-distribution
detection without weakening the Round 08 frozen test result.
