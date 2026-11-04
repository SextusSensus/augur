# Round 15 Learned Observation-To-Belief Inference

Date: 2026-08-09

## Decision

Round result: **9/9 PASS**  
Accepted boundary: **learned temporal state inference from corrupted structured
observations, with calibrated risk affecting execution**  
Frontier comparable: **no**  
Project completion: **false**

## Scientific Question

Can a compact learned estimator reconstruct task-relevant physical state from
noisy, missing, delayed, and conflicting structured measurements without
accessing privileged test state, outperform declared filters on aggregate, and
make its uncertainty alter a downstream control decision?

This round does not process images, video, language, lidar, or raw sensor
signals. It tests the reasoning core after an external sensor adapter has
already produced typed position, timing, confidence, and action records.

## Method

The estimator receives three temporal lags of controlled-body measurement,
reported uncertainty, age, confidence, and robot position; two prior commands;
task and embodiment descriptors; and an analytical propagation estimate. Its
33 features feed a physics-residual ridge model:

\[
\hat{x}_t=x^{\mathrm{analytical}}_t+W^\top
\left(\frac{\phi_t-\mu_{\mathrm{train}}}{
\sigma_{\mathrm{train}}}\right)+b.
\]

Seven episode-bootstrap members form the ensemble. Ridge strength is selected
only on the validation split. A split-conformal multiplier calibrates a risk
radius from ensemble disagreement and declared observation-risk floors. The
test split is excluded from fitting, normalization, selection, and calibration.

Training contains mixed corruption components, while test evaluation uses five
frozen schedules: clean noise, burst missingness, two-cycle delay, conflicting
measurements, and a combined schedule. There are 929 training samples, 216
validation samples, and 720 test samples. The ensemble has 476 learned scalar
parameters and selects ridge strength \(10^{-6}\).

## State-Inference Results

| Test regime | Learned RMSE | Last observation | Analytical filter | Coverage |
| --- | ---: | ---: | ---: | ---: |
| clean noise | 0.02196 m | **0.02186 m** | **0.02186 m** | 88.19% |
| burst missing | 0.02076 m | 0.04356 m | **0.01226 m** | 82.64% |
| delay two | **0.05016 m** | 0.08605 m | 0.08605 m | 88.19% |
| conflict | **0.01563 m** | 0.04586 m | 0.04586 m | 93.06% |
| combined | **0.04844 m** | 0.08092 m | 0.06626 m | 89.58% |
| aggregate | **0.03470 m** | 0.06071 m | 0.05390 m | 88.33% |

Aggregate learned RMSE is 57.15% of last-observation RMSE and 64.37% of the
analytical-filter RMSE. The learned model wins four of five regimes against the
last observation and three of five against the analytical filter. Its nominal
90% interval attains 88.33% aggregate coverage, so calibration is useful but
slightly under nominal.

The negative cases are material. Learning slightly degrades the clean-noise
regime, and the physics filter is substantially better during burst
missingness. The evidence supports a hybrid estimator, not unconditional
replacement of analytical propagation.

## Decision And Closed-Loop Effects

Across all 720 test samples, the action direction derived from learned belief
has 0.02138 rad mean error against a privileged-state oracle, versus 0.02446
for the last observation and 0.02456 for the analytical filter. The learned
ratio to the stronger baseline is 0.8743.

A fixed 0.05 m risk threshold triggers no cautious dispositions on clean noise,
but 48/144 on burst missingness, 120/144 on delay, and 108/144 on combined
corruption. In closed loop, high-risk reach estimates reduce speed; high-risk
push estimates switch to the analytical prior because slowing contact motion
would confound risk handling with the finite horizon.

On four held-out target-heavy episodes under combined online corruption, both
the learned-belief controller and last-observation controller succeed 4/4.
Learned belief averages 56.75 steps versus 46.50 and finishes at 0.02690 m
versus 0.02337 m. It therefore matches success while costing 10.25 more steps;
this experiment proves that uncertainty changes execution, not that the current
risk policy improves control efficiency.

## Reproducibility And Artifact Safety

- retraining reproduces the selection trace, conformal multiplier, and weights
  exactly;
- the checkpoint round trip is prediction-exact and verifies dataset lineage;
- loaders reject wrong lineage, non-finite calibration, invalid digests,
  zero normalization scales, non-finite intercepts, and malformed tensor
  shapes;
- the saved checkpoint is 40,465 bytes with SHA-256
  `520c5839a85f609790f28f092ac6f82b1ad4861da14ce893ae456ace30c44f53`.

## Accepted Claim And Limits

Accepted: a compact physics-residual ensemble learns temporal belief inference
for the declared structured reach/push domain, beats two filters on aggregate
unseen synthetic corruption, provides near-nominal calibrated risk, improves
oracle-relative action direction, and changes closed-loop execution.

Not accepted: raw-sensor perception, real sensor calibration, hardware state
estimation, general scene understanding, superior closed-loop efficiency,
nominal coverage in every regime, real-world robustness, or frontier
comparison.

Six critical project gaps remain:

1. real robot or hardware-in-the-loop evidence;
2. force, collision, and human-proximity safety;
3. external dataset conversion and an independent no-code user pilot;
4. broad learned collaboration;
5. external AI-system integration;
6. matched frontier benchmark comparison.

## Artifacts

- `src/belief_learning.py`: temporal samples, residual ensemble, calibration,
  online inference, and fail-closed checkpoint loading.
- `configs/round15_belief.json`: frozen training and acceptance configuration.
- `experiments/15_learned_belief_harness.py`: nine-case Gauntlet.
- `checkpoints/round-15-belief-ensemble-v0_1.json`: learned artifact.
- `data/round-15-learned-belief.json`: complete machine evidence.

## Next Round

Round 16 should expose consequence and plan-evaluation queries through a stable
external service contract, then test multiple actors sharing belief,
dependencies, safety state, and handoffs against isolated/private-state
baselines. Round 13B remains open until real hardware or a credible HIL target
is selected.
