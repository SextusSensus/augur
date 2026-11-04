# Round 52 Frozen Teacher-Forced Sequence Audit Plan

Date preregistered: 2026-08-09  
Status: **preregistered before sliced-result inspection**

## Question

Does the frozen Round 51 checkpoint preserve useful and physically valid
one-transition predictions throughout complete observed-state sequences, across
transition depth and action history, without retraining or predicted-state
feedback?

## Frozen inputs

- use the exact Round 50 calibration and interpolation sequences;
- load the exact Round 51 state and contact checkpoints;
- verify both upstream files and both core checkpoint identities;
- perform no fitting, model selection, calibration, threshold tuning, or
  checkpoint mutation;
- provide the true causal state at every transition (teacher forcing).

## Required strata

Report the full role and deterministic slices by:

1. transition index;
2. current action;
3. previous action (`START` at index zero);
4. complete action-prefix history through the current transition.

Every expected transition appears exactly once in every applicable partition.
Small history strata are descriptive and must contain finite predictions; gates
that compare errors require at least five examples and gates for AUROC require
both contact classes.

## Metrics and physical envelopes

For state, report position and velocity RMSE and their ratios to the same Round
51 baselines. For contact, report AUROC when defined, Brier score, prevalence
baseline improvement, and five-bin ECE. Also report:

- finite state and bounded probability coverage;
- joint state success: position error <= `0.04 m` and velocity error <=
  `0.75 m/s` on the same transition;
- position-step consistency: predicted displacement relative to the observed
  current position is finite and <= `0.20 m`;
- velocity magnitude <= `3.0 m/s`.

These envelopes diagnose catastrophic physical outputs; they do not assert
universal robot safety.

## Frozen gates

1. exact Round 50/51 file hashes, checkpoint identities, roles, and sequence
   membership;
2. zero training or checkpoint mutation and exact 22-feature causal interface;
3. every expected transition is covered exactly once with finite/bounded output;
4. each transition-index slice improves position by >= 20% and velocity by
   >= 10% over its corresponding baseline on calibration;
5. the same per-index state improvements hold on unseen-friction interpolation;
6. full-role contact AUROC >= 0.90, Brier improvement >= 20%, and ECE <= 0.15
   for both roles; every eligible index has AUROC >= 0.80, nonnegative Brier
   improvement, and ECE <= 0.20;
7. every eligible current-action and previous-action slice has position and
   velocity ratios < 1.0; all reported slices are finite;
8. at least 90% joint state success in each role, 100% physical-envelope
   containment, and no transition-index success rate below 80%;
9. malformed lineage, role leakage, duplicate/missing transitions, checkpoint
   mutation, future/target/friction injection, recursive-state substitution,
   invalid probabilities, and impulse-output attempts are refused;
10. metrics, strata, predictions, refusals, and core evidence reproduce
    byte-identically in another process while upstream artifacts remain unchanged.

## Claim boundary

Passing grants **frozen teacher-forced sequence consistency** for the existing
one-transition authorities on this task. It does not grant recursive/open-loop
rollout, long-horizon prediction, planning, control policy, hardware transfer,
or safety authority. No impulse magnitude is produced.

## Planned artifacts

- `configs/round52_teacher_forced_sequence_audit.json`;
- `experiments/52_teacher_forced_sequence_audit_harness.py`;
- `data/round-52-teacher-forced-sequence-audit.json`;
- `docs/rounds/52_frozen_teacher_forced_sequence_audit.md`.
