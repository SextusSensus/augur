# Round 233 Plan: Interval Frictional Prediction and Action

For a grounded single body under known horizontal force, normal-first Coulomb
dynamics reduce exactly to

`u=v+hF/m`, `v'=soft(u,mu h g)`,
`soft(u,a)=sign(u) max(|u|-a,0)`.

Given intervals for velocity, position, mass, and friction, bound `u` by endpoint
evaluation of `F/m`; because `soft` is monotone in `u`, evaluate friction endpoints
at the lower and upper `u` bounds to obtain an exact next-velocity enclosure.
Update position by interval addition `x'=x+h v'` and recurse over known forces.

Action selection remains separate from the world model. For each candidate constant
force and horizon, propagate intervals, reject any trace exceeding a declared speed
limit, and bound terminal squared target-velocity error. Propose a force only when
its worst-case cost plus a frozen margin is below every other feasible candidate's
best-case cost; otherwise abstain. A proposal never authorizes execution.

Require zero-width agreement with persistent point dynamics; containment of all
corners and 10,000 interior samples across stick/slip/mode-crossing cases; recursive
containment through 50 steps; uncertainty-width monotonicity; reflection equivariance;
robust selector agreement with exhaustive corner worst-case evaluation; nonvacuous
selection and near-tie/unsafe abstention; tighter intervals never increase
abstention on paired cases; midpoint-policy safety ablation; deterministic replay;
invalid interval refusal; and nongranting proposals.

This is exact for one grounded body, known force, known gravity, and interval-
bounded mass/friction/state. It does not cover vertical/lift uncertainty, coupled
contacts, stochastic calibration, arbitrary goals/actions, actuator dynamics,
closed-loop sensing, real-time latency, hardware safety, or deployment authority.
