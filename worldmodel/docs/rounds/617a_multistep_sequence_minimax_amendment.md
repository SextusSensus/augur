# Round 617 amendment: multistep sequence minimax bridge

Status: sealed; preregistered before ABI v264 implementation  
Parent plan: `617_multistep_action_conditioned_scene_rollout_plan.md`

## Reason for amendment

ABI v263 certifies one bounded action sequence. Gate 4 of the parent plan also
requires several complete sequences to enter the same robust scene minimax decision.
That comparison must preserve each sequence's final physical consequence and reject
unresolved trajectories; selecting from isolated first actions would not satisfy the
gate.

## Construction

For minimax candidate \(i\), recompute its ABI v263 rollout and join it to the
exogenous ABI v260 scene matrix by `rollout_id == action_candidate_id`. Define

\[
J_i=\max_s J_{i,s}^{260}
    +\lambda\sum_d w_d\lvert x^{263}_{i,H,d}-x_d^\star\rvert.
\]

A candidate is robust only when every v260 scene is admissible and its complete
rollout contains no unresolved step. ABI v264 proposes the unique lowest-cost robust
sequence, abstains on a tolerance-level tie or when none is robust, and never grants
execution authority.

## Additional gate

Holding the initial state, scene matrix, target, and first action fixed, changing a
later action must change the selected sequence when its certified final physical
consequence changes the unique minimax optimum.
