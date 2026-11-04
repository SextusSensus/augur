# Round 252 Plan: Causal Generalized Dynamics Transition

Round 251 stores contact relations but does not advance mechanical state. This
round preregisters a deterministic semi-implicit transition in Euclidean
generalized coordinates.

For state `(q_k,v_k)`, SPD generalized inertia `H`, generalized force `tau`,
contact Jacobian `J`, contact impulse `lambda`, and `dt>0`, define

`p = dt tau + J^T lambda`,

`v_(k+1) = v_k + H^-1 p`,

`q_(k+1) = q_k + dt v_(k+1)`.

The transition must expose the momentum increment and certify the exact discrete
kinetic identity

`T_(k+1)-T_k = v_k^T p + 0.5 p^T H^-1 p`,

up to floating-point residual. It advances a monotone step/time pair, stores the
applied evidence, and grants no action authority.

Preregister zero-input constant-velocity motion, constant-force analytic motion,
pure impulse velocity jump, random full-SPD momentum balance, kinetic identity,
orthogonal generalized-coordinate equivariance, contact permutation invariance,
deterministic replay, malformed/non-SPD refusal, nonmutation, exact accounting,
and nongranting outputs. This round treats `q` as Euclidean. It does not update
SO(3)/SE(3) configurations, discover contacts, select actions, or authorize
hardware.
