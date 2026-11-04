# Round 229 Plan: Multi-Contact Coulomb Complementarity

For interleaved normal/tangential impulses and contact velocity
`w=A lambda-d`, solve the contact-wise law

- `0 <= lambda_ni perpendicular to w_ni >= 0`;
- `lambda_ti = clip(lambda_ti-w_ti/A_titi,
  -mu_i lambda_ni,+mu_i lambda_ni)`.

Use deterministic projected Gauss-Seidel: update each normal coordinate from the
current coupled state, then update its tangent coordinate under the new normal
bound. Unlike the rejected joint cone QP, tangential demand at a separating
contact cannot create its own normal support; coupled impulses from other contacts
may change normal velocity through the physical operator.

Convergence requires bounded normal projected residual, tangential projected
residual, normal complementarity, unilateral velocity, and friction bounds.
Iteration exhaustion returns no impulse state. Validate one-time symmetry and
positive definiteness before sparse CSR sweeps.

Require exact zero for globally separating states with arbitrary tangential demand;
single-contact agreement with Round 226; independent mode-enumeration agreement
for small systems over separation/stick/positive-slip/negative-slip assignments;
zero-friction agreement with the normal LCP; passivity; tangent-reflection and
contact-permutation equivariance; deterministic convergence through 16 coupled
contacts; exact sparse-term accounting; budget no-state refusal; malformed inputs
refused; and nongranting outputs.

This is compliant planar point-contact mechanics. It does not establish rigid
redundant uniqueness, three-dimensional friction cones, rolling/torsional friction,
persistent contact, PyBullet native multi-contact parity, real-time latency,
hardware safety, or deployment authority.
