# Round 222: Frictional Cone Contact Reasoning

Result: **PASS**, 11/11 gates.

The new sparse solver minimizes a compliant contact-space quadratic over a
product of planar Coulomb wedges. Exact two-dimensional projection is feasible
and idempotent over 1,500 random cases. Across 180 one-to-three-contact systems,
solutions agree with an independent constrained optimizer within `7.32e-7` and
objectives within `5.75e-13`. With `mu=0`, 120 cases match the scalar nonnegative
complementarity solver within `2.22e-10` and produce zero tangential impulse.

Mechanically coupled chains converge deterministically through 32 contacts. The
largest case uses 376 CSR nonzeros, 573 iterations, and 215,448 matrix terms.
Maximum projected-gradient residual is `9.99e-10`, cone violation is zero, and
every accepted objective improves over zero impulse. Contact permutation error
is `8.33e-17`; rebuilt global-rotation errors are below `2.23e-16`. A one-iteration
budget returns no impulse state, malformed non-SPD and friction inputs fail, and
all outputs remain nongranting.

This is a compliant convex maximum-dissipation mechanism. It does not prove the
full rigid nonsmooth Coulomb time-stepping law, stick-slip uniqueness, deformable
contact, learned friction, simulator transfer, real-time latency, hardware safety,
or deployment authority.
