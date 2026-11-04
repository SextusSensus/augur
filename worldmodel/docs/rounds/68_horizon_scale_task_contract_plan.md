# Round 68 Horizon-Scale Task Contract Plan

Date preregistered: 2026-08-09  
Status: **preregistered before rescoring the Round 67 tree**

## Hypothesis

Three-step targets with terminal velocity and scheduled intermediate progress
will remove wait/order equivalences and produce a decision-diverse oracle
planning benchmark on the immutable Round 67 physical tree.

## Dimensioned objective

For cumulative displacement `D_t` after transition `t`, horizon `H=3`, target
displacement `g`, final object velocity `v_H`, and target velocity `v_g`:

`U = -|D_H-g|/e - w_o max(D_H-g,0)/o - w_v |v_H-v_g|/v_s`

`    - w_p sum_t |D_t-(t/H)g|/p_s - w_c sum_t C_t`

`    - w_j sum_t J_t/(0.20 N*s) - w_a sum_t ||a_t||/(1.50 m/s)`.

All terms are dimensionless. Terminal error and overshoot are charged once;
progress timing and physical costs accumulate. Exact sequence ties use
lexicographic action-name tuple ordering.

## Frozen task suite

Targets are based on three-transition command kinematics and task semantics,
not inspection of Round 67 sequence outcomes:

| Task | `g` | `v_g` | `e` | `o` | `v_s` | `p_s` | `w_o` | `w_v` | `w_p` | `w_c` | `w_j` | `w_a` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| hold | 0.00 m | 0.00 m/s | .01 | .01 | .10 | .02 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | .50 |
| micro_delivery | .04 m | 0.00 m/s | .015 | .015 | .15 | .03 | .75 | .50 | .40 | .20 | .40 | .15 |
| precision_delivery | .10 m | 0.00 m/s | .02 | .02 | .20 | .05 | .75 | .60 | .50 | .10 | .25 | .10 |
| controlled_delivery | .18 m | 0.00 m/s | .03 | .03 | .25 | .07 | .50 | .50 | .35 | .10 | .20 | .08 |
| rapid_delivery | .30 m | .30 m/s | .05 | .05 | .30 | .10 | .20 | .25 | .60 | .05 | .05 | .02 |
| gentle_delivery | .14 m | 0.00 m/s | .03 | .03 | .20 | .06 | 1.00 | .75 | .30 | .50 | 1.00 | .15 |

## Frozen gates

1. exact Round 67 evidence hash and immutable tree, exact six tasks, equation,
   units, scales, weights, horizon, direction, and tie rule;
2. exactly 48 oracle plans with 343 complete candidates each; zero simulator
   reruns and zero learned-model reads;
3. at least four distinct optimal first actions overall and at least three in
   calibration and unseen roles;
4. no first action exceeds 70% in any scope;
5. every context uses at least three first actions across tasks;
6. `idle`, a low/medium push, and a high/oblique action all occur as first
   actions, preventing a wait-versus-single-action benchmark;
7. at least 75% unique optimal sequences with margin >=0.02; finite utilities;
8. hold selects `idle` first in every context and rapid delivery never selects
   `idle` first, establishing basic semantic directionality;
9. wrong units/equation/horizon/identity, negative/nonfinite scales/outcomes,
   missing trajectory state, duplicate action sequence, target/model injection,
   and simulator invocation refuse;
10. suite, utilities, plans, metrics, refusals, and identities reproduce while
    Round 67 remains byte-identical.

## Claim boundary

Passing accepts an oracle-identifiable three-transition planning benchmark. It
does not establish learned recursive prediction or planning, execution,
hardware transfer, safety, or deployment.

## Planned artifacts

- `src/horizon_task_objective.py`;
- `configs/round68_horizon_scale_task_contract.json`;
- `checkpoints/round-68-horizon-task-suite-v0_1.json`;
- `experiments/68_horizon_scale_task_contract_harness.py`;
- `data/round-68-horizon-scale-task-contract.json`;
- `docs/rounds/68_horizon_scale_task_contract.md`.
