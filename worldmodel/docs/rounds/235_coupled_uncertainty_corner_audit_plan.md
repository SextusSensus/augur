# Round 235 Plan: Coupled-Contact Uncertainty Corner Audit

For fixed positive-definite contact operator `A`, uncertain demand `d` and friction
`mu` pass through a piecewise Coulomb complementarity map

`lambda = C(A,d,mu)`.

Scalar endpoint monotonicity from Round 233 does not imply that every component of
`C` is extremized at a parameter-box corner. A source-only search found an interior
tangential impulse outside the hull of all corners. Freeze that case for
reproduction, then use a disjoint deterministic evaluation population to test
whether the failure generalizes.

Implement two distinct contracts:

1. A finite hypothesis set may be solved exhaustively; its componentwise hull is
   exact for that declared finite set.
2. Box corners are diagnostic samples of a continuous box, not a certified
   enclosure. Return their hull with `continuous_box_certified=false`, and never
   authorize execution.

Require reproduction of the source counterexample; at least one independent
interior violation; zero-width agreement with point solving; exact finite-set
hulls; global-separation noninteraction; tangent-reflection and contact-permutation
equivariance; scenario-budget no-state refusal; malformed input refusal;
deterministic replay; and nongranting outputs.

This round audits uncertainty semantics. It does not construct a certified
continuous reachable set, cover uncertain `A`, persistent contact, feedback,
hardware, or deployment.
