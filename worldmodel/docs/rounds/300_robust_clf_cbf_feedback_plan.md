# Round 300 preregistration: robust CLF-CBF feedback

## Mathematical contract

Compose the accepted task-space control-Lyapunov certificate with a discrete
control-barrier certificate for a polyhedral position-safe set:

`h(p) = b - A p >= 0`,

`h(p_next_s) >= (1-alpha) h(p)` for every declared scenario `s`, with
`0 < alpha <= 1`.

Only actions satisfying both the CLF and all CBF inequalities may be proposed.
An initially unsafe world, physical simulation failure, or empty joint-feasible
set must produce explicit abstention.

## Evaluation

Use `P=diag(1,0,0)` and the low/high-mass scenarios. First construct a near-wall
one-step fixture where unconstrained CLF feedback prefers an action that violates
the wall barrier while another jointly feasible action exists; require the CBF
layer to intervene. Then run 20-step zero-velocity safety rollouts from three
declared x velocities on both actual masses.

Require valid CLF and CBF inequalities for every selected action, nonnegative
realized barrier values throughout every rollout, explicit unsafe-input and
physics-failure abstention, malformed-barrier rejection, exact bounded work,
scenario/action order and replay invariance, source-world isolation, and
nongranting authority.

Passing establishes only finite-scenario invariance of the declared linear wall
constraint and finite rollout fixtures. It does not establish collision safety
for arbitrary geometry, sampled-data robustness under delay, actuator limits
beyond the declared wrench set, global feasibility, hardware safety, or authority.
