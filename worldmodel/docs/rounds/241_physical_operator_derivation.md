# Round 241: Physical Operator Derivation

Result: **PASS**, 10/10 gates.

The abstract contact-operator interval is now derived from bounded robot physics:

`A = J diag(H^-1) J^T + C I`,

where `J` is the contact-coordinate Jacobian, `H` contains positive diagonal
generalized translational masses or rotational inertias, and `C` is compliant
regularization. Each `A_ij` is enclosed by interval products of
`J_ik J_jk/H_k`; mirrored construction preserves exact symmetric endpoints. The
artifact records all source intervals, dimensions, formula, and dependency model.

All 90 physical boxes through three contacts certify end-to-end, including 50
slip-mode boxes. Every one of 20,480 exhaustive one-contact combinations of
Jacobian, inertia, compliance, demand, and friction endpoints is contained by both
the derived operator interval and the composed impulse hull. The same holds for
20,070 sampled multi-contact mechanisms; every sampled operator is SPD and every
contact mode remains consistent.

Zero-width derivation matches direct matrix construction within `3.55e-15`.
Widening physical inputs never narrows any operator component. Tangent reflection
and contact permutation errors are zero; generalized-DOF permutation error is
`3.55e-15`. Invalid inertia raises a schema/physical-domain error, while a broad
but well-formed unsupported mechanism returns `abstained_physical_reachability`
with no impulse. Provenance and replay are deterministic and outputs nongranting.

This assumes diagonal generalized inertia and elementwise-independent intervals.
It does not certify a full correlated articulated inertia matrix, derive Jacobians
from uncertain robot pose/geometry, cross contact modes, establish real-time
operation, hardware safety, or execution authority.
