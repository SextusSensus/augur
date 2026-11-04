# Round 07 Dataset, Benchmark, And Replay

Date: 2026-08-08

## Decision

Round result: **8/8 PASS**  
Accepted boundary: **reproducible synthetic training substrate**  
Learned model: **not yet implemented**

## Hypothesis

A versioned structured trajectory format can preserve the scientific meaning
needed for training while supporting deterministic generation, episode-isolated
splits, replay, corruption detection, physical/virtual provenance, and fair
baseline evaluation without changing model identity.

## Implemented

- `src/datasets.py`: embodiment, trajectory-step, trajectory, and manifest
  contracts; episode splitting; checksums; persistence; split-aware replay.
- `src/benchmarks.py`: deterministic planar reach and simplified contact-push
  generators; persistence and analytical baselines; position-error evaluation.
- `experiments/07_dataset_harness.py`: adversarial Round 07 Gauntlet.
- `data/round-07-planar-v0_1/`: frozen records, manifest, and dataset card.
- `data/round-07-dataset.json`: machine-readable evidence.

## Dataset

The frozen dataset contains 36 episodes and 428 transitions across reach and
push. Every transition retains observations and provenance, prior/resulting
canonical states, typed actions, embodiment, goals, constraints, rewards,
outcomes, termination, masks, quality flags, configuration, software version,
seeds, timing, calibration, and source kind.

Train/validation/test splits contain 26/6/4 whole episodes. Every split contains
both task families. No adjacent transitions from an episode can cross splits.
The manifest SHA-256 binds the split definition to the exact records.

## Dynamics Used To Generate Ground Truth

Reach uses planar velocity control:

\[
x_{t+1}=x_t+v_t\Delta t.
\]

Push introduces contact and an episode-specific hidden efficiency
\(\eta\in[0.60,0.92]\):

\[
x^{object}_{t+1}=
\begin{cases}
x^{object}_t+\eta v_t\Delta t, & \lVert x^{robot}_t-x^{object}_t\rVert\leq 0.08,\\
x^{object}_t, & \text{otherwise}.
\end{cases}
\]

The analytical baseline assumes \(\eta=1\). It is exact for reach but
misspecified for push, creating a measurable system-identification/residual
prediction problem for Round 08.

## Held-Out Baselines

| Baseline | Overall test RMSE | Reach test RMSE | Push test RMSE |
| --- | ---: | ---: | ---: |
| Persistence/no change | 0.047634 m | See machine evidence | See machine evidence |
| Analytical kinematics | 0.027505 m | 0.000000 m | 0.038898 m |

The analytical prior outperforms persistence on every frozen split. This is a
baseline characterization, not a learned-model result.

## Adversarial Checks

The harness proves deterministic regeneration and seed sensitivity; split
isolation and task coverage; rejection of frame, type, timing, leakage and
checksum corruption; deterministic split-aware replay; real numeric noise and
missing-state annotations; intervention diversity; and fair shared-split
baseline evaluation.

## Critic Note

This is synthetic planar data. Contact is reduced to a scalar efficiency;
observational noise is illustrative; reach and push share a simple point robot;
and source-kind labels do not constitute live physical/virtual transfer. The
dataset validates infrastructure and creates a falsifiable learning task. It
does not prove learned physics, robustness, embodiment transfer, or real-world
understanding.

## Next Required Proof

Round 08 must train a compact one-step action-conditioned dynamics model using
only the training split, select through validation, evaluate once on the frozen
test split, and compare against both baselines. It must not receive hidden
generator-only parameters as inputs.
