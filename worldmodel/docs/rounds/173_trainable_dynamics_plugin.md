# Round 173 — Trainable Structured Dynamics Plugin

## Outcome

Round 173 replaces the analytical ABI demonstrator with the first checkpointed
model trained through the new deployment boundary. The 28-parameter ridge model
learns action-conditioned next velocity, contact occurrence, and impulse from
structured SI-unit transitions. It exports a dependency-free safe-JSON
checkpoint, recursively predicts nine future states, and plugs into the frozen
Round 172 runtime without changes to planning or decision code.

The smoke dataset contains 240 deterministic virtual transitions: 200 fit rows
and 40 disjoint calibration rows. Calibration residuals determine rollout
uncertainty. The checkpoint also records its exact dataset hash, feature and
target order, support envelope, training algorithm, immutable training run, and
explicitly nongranting authority.

## Interpretation

This is real parameter fitting, but it is not evidence that the learned model
understands the real physical world. The fixture is synthetic and deliberately
simple. The result proves that users can train a model and connect it to the
runtime contract without modifying the runtime mathematics. Subsequent rounds
must add a nonlinear model family, real structured trajectories, stronger
uncertainty calibration, and held-out causal benchmarks.

The trained plugin proposes `push_positive_x` for matched physical and virtual
requests and abstains when initial velocity lies beyond its learned envelope.
It retains zero simulation eligibility, zero hardware approval, and zero command
authority. Evidence is recorded in
`data/round-173-trainable-dynamics-plugin.json`.
