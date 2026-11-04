# Round 61 Dimensioned One-Step Task Objective Plan

Date preregistered: 2026-08-09  
Status: **preregistered before action-selection result inspection**

## Question

Given Round 60-authorized one-step causal outcomes, can a separately declared,
dimensionally valid objective select actions that agree with matched simulator
utility and avoid harmful regret?

## Task and objective

Task: move the object in positive x while discouraging force transfer, large
normal impulse, and excessive commanded speed.

For candidate action `a`, define dimensionless utility:

`U = dx/0.02m - 0.10*C - 0.10*J/(0.20N*s) - 0.05*||a||/(1.50m/s)`.

Here `dx` is next object x minus current object x, `C` is the authorized binary
contact causal score, `J` is nonnegative unconditional normal impulse, and
`||a||` is action speed. Every term and scale is explicit; weights are frozen
before evaluation. Higher utility is preferred.

## Authority boundary

The objective contract binds the exact Round 60 contract/evidence identities and
requires authorized position x, contact causal score, impulse, and action vector.
Velocity is not consumed by this objective. Missing/invalid authority causes
refusal rather than implicit fallback.

## Evaluation

For each of five calibration and three unseen paired groups:

- compute predicted utility from Round 60 projected outcomes;
- compute oracle audit utility from matched simulator outcomes using the same
  equation (targets are evaluation-only);
- select the maximum predicted utility with deterministic lexicographic action
  tie-breaking;
- report top-set accuracy, pairwise utility ordering, normalized regret, and
  selected-versus-idle oracle utility;
- perform frozen ±20% independent perturbations of each cost weight as a
  sensitivity diagnostic without changing the accepted objective.

## Frozen gates

1. exact Round 50/56/60 lineage, Round 60 authority/contract identities, action
   vectors, units, and five-action group membership;
2. exact dimensionless equation, scales, weights, higher-is-better direction,
   and deterministic tie rule;
3. objective consumes only authorized causal quantities and performs zero
   target/friction/trace reads during selection;
4. calibration oracle top-set action accuracy >=0.80 and pairwise utility
   ordering accuracy >=0.90;
5. unseen oracle top-set action accuracy >=2/3 and pairwise ordering >=0.90;
6. calibration mean normalized regret <=0.10 and maximum <=0.30;
7. unseen mean normalized regret <=0.10 and maximum <=0.30;
8. every selected action has oracle utility >= idle utility; >=80% selections
   remain unchanged under each frozen cost-weight perturbation;
9. missing authority, wrong identity/unit/scale/direction, negative or nonfinite
   physical quantities, action mismatch, target/friction/trace injection, and
   unsigned objective use are refused;
10. objective artifact, utilities, rankings, selections, regret, sensitivity,
    refusals, and evidence reproduce byte-identically while upstream artifacts
    remain unchanged.

Normalized regret is `(oracle_best - oracle_selected) / max(1, abs(oracle_best))`.

## Claim boundary

Passing grants one-step action selection for this explicit positive-x objective
on matched Round 50 simulation. It does not grant multi-step planning, a general
reward function, policy learning, hardware deployment, or safety.

## Planned artifacts

- `src/task_objective.py`;
- `configs/round61_dimensioned_task_objective.json`;
- `checkpoints/round-61-task-objective-v0_1.json`;
- `experiments/61_dimensioned_task_objective_harness.py`;
- `data/round-61-dimensioned-task-objective.json`;
- `docs/rounds/61_dimensioned_task_objective.md`.
