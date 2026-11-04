# Round 222 Plan: Frictional Cone Contact Reasoning

For `m` planar contacts, stack impulses as
`lambda=(lambda_n1,lambda_t1,...,lambda_nm,lambda_tm)` and solve the convex
maximum-dissipation surrogate

`min 0.5 lambda^T A lambda - d^T lambda`, subject to
`lambda_ni >= 0` and `|lambda_ti| <= mu_i lambda_ni`.

Here `A=J M^-1 J^T + epsilon I` is a symmetric positive-definite contact-space
operator, `d` is free-motion contact demand, and `epsilon>0` is declared
compliance. Use projected gradient with a sparse CSR product and conservative
step based on the maximum absolute row sum. Project each `(normal,tangent)` pair
exactly onto its two-dimensional Coulomb wedge. Convergence is the scaled
projected-gradient fixed-point residual; exhaustion returns no impulse state.

Preregister these gates: exact wedge feasibility/idempotence/polar cases; agreement
with independent constrained optimization on small systems; frictionless-limit
agreement with the scalar nonnegative solve; cone/KKT/objective bounds; contact-
order equivariance; global planar-rotation invariance of mechanically rebuilt
operators; deterministic convergence through 32 coupled contacts; sparse-term
accounting; insufficient-budget no-state refusal; invalid non-SPD/friction inputs
refused; and nongranting outputs.

This formulation is a convex compliant maximum-dissipation contact layer. It is
not a proof of the full nonsmooth Coulomb time-stepping problem, stick-slip
uniqueness under rigid redundancy, deformable contact, learned friction, simulator
transfer, real-time latency, hardware safety, or deployment authority.
