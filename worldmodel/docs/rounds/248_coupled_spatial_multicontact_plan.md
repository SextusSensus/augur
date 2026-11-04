# Round 248 Plan: Coupled Spatial Multi-Contact

Let impulses be grouped as `lambda_i=(lambda_ni,lambda_ti)` with two tangential
coordinates per contact and coupled velocity `w=A lambda-d`. Allow symmetric SPD
off-diagonal blocks between contacts, while requiring each diagonal contact block
to have zero normal/tangent coupling.

Use deterministic contact-wise best-response Gauss-Seidel. For contact `i`, hold
the other impulses fixed, form
`d_i^eff=d_i-sum_(j!=i) A_ij lambda_j`, and apply the regime-correct Round 246
single-contact law to `(A_ii,d_i^eff,mu_i)`. This jointly updates the normal
impulse and minimizes the local tangential quadratic over
`||lambda_ti||2<=mu_i lambda_ni`. This is not a joint convex cone minimization,
and no such equivalence is claimed.

After every sweep, require all of:

- nonnegative normal impulses and velocities;
- bounded normal complementarity products;
- every tangential impulse inside its contact disk;
- bounded projected tangent fixed-point residual using the local disk minimizer;
- nonpositive global contact objective.

Iteration exhaustion must expose no impulse. Preregister single-contact reduction
to Round 246; block-diagonal reduction to Round 247; exact global separation;
agreement with an independently iterated simultaneous Jacobi fixed point; mixed coupled
regimes; tangent-frame rotation and contact-permutation equivariance; deterministic
convergence through increasing contact counts; work accounting; budget refusal;
malformed/operator refusal; and nongranting output.

Important risk: contact-wise disk projection may converge to a fixed point that is
not the global solution of the nonconvex Coulomb complementarity problem, or may
fail under strong coupling. The evaluation must preserve such a negative result.
This round does not cover rolling/torsional friction, persistence, hardware, or
execution authority.
