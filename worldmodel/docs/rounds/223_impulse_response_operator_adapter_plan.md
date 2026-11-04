# Round 223 Plan: Impulse-Response Contact-Operator Adapter

Define a checkpoint-neutral planar scene contract containing body masses and
velocities, contact body pairs, unit normal/tangent frames, friction coefficients,
and declared compliance. Extract the frictional solver inputs `(A,d,mu)` by two
independent paths:

1. analytic backend: assemble `J`, then `A=J M^-1 J^T+epsilon I` and `d=-Jv`;
2. probe backend: treat velocity stepping and relative-velocity observation as
   black-box simulator calls, apply every unit contact impulse, and recover each
   column of `A` from the observed response plus declared compliance.

The probe backend must not call analytic assembly. A validator compares symmetry,
positive definiteness, operator/demand/friction differences, and refuses transfer
when tolerances fail. Only validated operators may enter the Round 222 cone solver.

Require backend agreement across chain, branching, and cyclic scenes through 16
contacts; transferred impulse/objective agreement; global rotation and body/contact
relabeling invariance; correct zero-free-velocity demand; deterministic probing;
explicit probe-call accounting; rejection of nonunit frames, invalid bodies, mass,
friction, or compliance; detection of sign, response, and compliance corruption;
no-state failure; and nongranting outputs.

These are two local analytical implementations of a simulator-style interface.
They establish extraction mechanics and backend cross-checking, not compatibility
with MuJoCo, Isaac, Bullet, Drake, real sensor estimates, deformable contact,
wall-clock latency, hardware safety, or deployment authority.

Harness audit note: the first relabeling run incorrectly remapped the `-1` ground
sentinel through NumPy negative indexing and failed that gate. The invariant
transformation was corrected to remap only nonnegative body identifiers; no scene,
tolerance, backend, or outcome gate changed.
