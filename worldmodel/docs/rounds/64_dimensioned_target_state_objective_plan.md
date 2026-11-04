# Round 64 Dimensioned Target-State Objective Plan

Date preregistered: 2026-08-09  
Status: **preregistered before inspecting Round 63 per-action outcomes**

## Hypothesis

Explicit terminal targets and overshoot costs will make controlled intermediate
commands rational, producing at least three oracle-optimal strategies from the
frozen Round 63 outcomes without retuning actions or physics.

## Mathematical contract

For measured displacement `dx` and desired displacement `g`, maximize

`U = -|dx-g|/e - w_o max(dx-g,0)/o - w_c C - w_j J/(0.20 N*s) - w_a ||a||/(1.50 m/s)`.

Here `e` and `o` are positive distance scales in metres, `C` is binary
force-bearing contact, `J` is normal impulse in newton-seconds, and `a` is the
velocity command. Utility is dimensionless. Exact ties use lexicographic action
name. Goals are explicit user/task inputs, never inferred hidden rewards.

## Frozen goal suite

Target distances were selected from commanded kinematic scales and robotics
task semantics, not Round 63 outcome inspection:

| Goal | `g` | `e` | `o` | `w_o` | `w_c` | `w_j` | `w_a` |
|---|---:|---:|---:|---:|---:|---:|---:|
| hold | 0.000 m | 0.010 m | 0.010 m | 1.00 | 1.00 | 1.00 | 0.50 |
| micro_place | 0.015 m | 0.010 m | 0.010 m | 0.50 | 0.20 | 0.40 | 0.15 |
| precision_place | 0.040 m | 0.015 m | 0.015 m | 0.75 | 0.10 | 0.25 | 0.10 |
| controlled_place | 0.080 m | 0.020 m | 0.020 m | 0.50 | 0.10 | 0.20 | 0.08 |
| rapid_place | 0.160 m | 0.030 m | 0.030 m | 0.20 | 0.05 | 0.05 | 0.02 |
| gentle_place | 0.060 m | 0.020 m | 0.020 m | 1.00 | 0.50 | 1.00 | 0.15 |

## Frozen evidence boundary

Read only Round 63 simulator-oracle outcomes. Do not rerun physics, change an
action, inspect a world-model prediction, or fit any objective parameter.

## Frozen gates

1. exact Round 63 evidence hash, 56 frozen trials, eight contexts, seven exact
   actions, and zero simulator reruns or model reads;
2. exact equation, units, scales, six goals, direction, and tie rule;
3. exactly 48 decisions with seven candidates each;
4. at least three distinct selected actions overall and in each role;
5. `idle`, at least one low/medium action (`cautious_push` or `steady_push`),
   and at least one high/oblique action are each selected;
6. no action exceeds 70% selection frequency overall or in either role;
7. every context changes choice across at least three goals;
8. at least 75% unique optima with margin >=0.02; finite utilities;
9. malformed units/equation/identity, negative/nonfinite values, duplicate
   goals/actions, target injection into outcome fields, and model fields refuse;
10. objectives, utilities, decisions, metrics, and refusals reproduce in a
    child process while Round 63 remains unchanged.

## Claim boundary

Passing accepts a target-conditioned oracle decision benchmark. It does not
show that the world model can select actions, plan, control hardware, or satisfy
safety requirements.

## Planned artifacts

- `src/target_state_objective.py`;
- `configs/round64_dimensioned_target_state_objective.json`;
- `checkpoints/round-64-target-objective-suite-v0_1.json`;
- `experiments/64_dimensioned_target_state_objective_harness.py`;
- `data/round-64-dimensioned-target-state-objective.json`;
- `docs/rounds/64_dimensioned_target_state_objective.md`.
