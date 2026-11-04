# Round 67 Three-Transition Planning Substrate Plan

Date preregistered: 2026-08-09  
Status: **preregistered before sequential simulator generation**

## Question

Do the accepted Round 63 physical contexts, seven actions, and Round 64 goals
form a deterministic, decision-diverse three-transition benchmark suitable for
auditing receding-horizon world-model planning?

## Frozen tree

For every one of the eight Round 63 contexts, construct a depth-3 tree over the
same seven actions. Every history prefix of length 0, 1, or 2 is replayed from
the exact initial state, then branched across all seven next actions. This gives
`1+7+49=57` nodes, `7+49+343=399` branches per context, and 3,192 branch
outcomes overall. Each transition remains `0.20 s` at `1/240 s` physics steps.

## Frozen cumulative objective

For an action sequence, use the Round 64 goal contract with cumulative object
displacement `D`, any-contact count `sum C_t`, total impulse `sum J_t`, and
summed normalized action effort `sum ||a_t||/(1.50 m/s)`. Terminal error and
overshoot are charged once:

`U_H = -|D-g|/e - w_o max(D-g,0)/o - w_c sum C_t - w_j sum J_t/(0.20 N*s) - w_a sum ||a_t||/(1.50 m/s)`.

Exact sequence ties use lexicographic action-name tuple ordering.

## Frozen gates

1. exact Round 63/64 lineage, simulator source, contexts, actions, goals,
   geometry, units, `dt`, duration, and horizon;
2. exactly 3,192 replay runs, 456 matched nodes, and 3,192 branch outcomes with
   seven candidates per node and no learned-model reads;
3. identical pre-state and history telemetry across all seven branches of each
   node, with exact parent-child state continuity;
4. finite positions, velocities, contact, impulse, and energy; workspace and
   speed bounds hold;
5. exactly 48 goal-context oracle planning decisions and 343 complete sequences
   per decision;
6. at least three distinct oracle-optimal first actions overall and in each
   role; no first action exceeds 70% in any scope;
7. every context changes first action across at least three goals;
8. at least 75% unique optimal sequences with utility margin >=0.02 and finite
   cumulative utilities;
9. invalid history/action/context, excessive speed, wrong horizon/duration,
   negative/nonfinite cumulative outcome, target/model injection, and changed
   lineage refuse;
10. tree, oracle plans, metrics, refusals, and identities reproduce in a child
    process while all upstream artifacts remain unchanged.

## Claim boundary

Passing accepts only a three-transition simulator-oracle planning benchmark.
It does not establish learned recursive prediction, planning, policy execution,
hardware, safety, or deployment.

## Planned artifacts

- `src/planning_tree.py`;
- `configs/round67_three_transition_planning_substrate.json`;
- `experiments/67_three_transition_planning_substrate_harness.py`;
- `data/round-67-three-transition-planning-substrate.json`;
- `docs/rounds/67_three_transition_planning_substrate.md`.
