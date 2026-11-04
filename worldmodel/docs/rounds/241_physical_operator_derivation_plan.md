# Round 241 Plan: Physical Operator Derivation

For contact-coordinate Jacobian `J` and diagonal generalized inertia `H`, derive
the effective contact operator

`A = J H^-1 J^T + C I`.

`H` entries represent translational masses or rotational inertias in their
corresponding generalized coordinates; Jacobian columns carry the complementary
units. Given intervals for every `J_ik`, positive `H_k`, and nonnegative compliance
`C`, compute each `A_ij` by rigorous interval multiplication over
`J_ik J_jk / H_k` and interval summation. Construct `A_ji` from the identical
bound, preserving exact symmetric endpoints. Record source intervals and formula
metadata as physical provenance.

Compose the derived operator box with Round 240's demand/friction reachability.
Malformed dimensions, nonfinite values, negative compliance, or nonpositive
inertia raise validation errors. Well-formed but physically unsupported boxes
return downstream no-state statuses rather than exceptions.

Require point equality with direct `J H^-1 J^T+C I`; containment of at least
10,000 explicit one-contact physical corners and 20,000 multi-contact samples;
sampled SPD; successful end-to-end reachability through three contacts; interval-
width monotonicity; tangent reflection, contact permutation, and generalized-DOF
permutation equivariance; malformed-versus-unsupported taxonomy; deterministic
provenance/replay; and nongranting outputs.

This uses diagonal generalized inertia and interval-independent inputs. It does not
model full articulated inertia correlations, derive Jacobians from uncertain pose,
cross contact modes, establish real-time operation, or authorize hardware.
