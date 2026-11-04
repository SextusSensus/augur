# Round 254 Plan: Compensated Lie-Group Pose State

Round 253 remains 9/10 because naive repeated Cartesian addition exceeds the
fixed `2e-13` long-rollout translation threshold. This round preregisters a new
state rather than changing that evidence or threshold.

Retain `R_(k+1)=R_k Exp(dt [omega]_x)`. For translation increment `d=dt v`, store
an explicit three-vector compensation `c` and apply Kahan accumulation:

`y=d-c`, `p_new=p+y`, `c_new=(p_new-p)-y`.

Initialization sets `c=0`; every transition preserves it in the state and records
its norm. Preregister the exact Round 253 10,000-step case at the unchanged
`2e-13` translation threshold, comparison against naive accumulation, 100,000
mixed-scale increments against componentwise `math.fsum`, SO(3) manifold
preservation, zero/analytic reductions, same-twist composition when histories are
equivalent, world-frame and body-basis equivariance within floating tolerance,
deterministic replay/nonmutation, malformed-compensation refusal, explicit
provenance, and nongranting authority. This repairs numerical pose kinematics;
it does not add spatial wrench dynamics, collision detection, action selection,
or hardware authority.
