# Round 301 preregistration: environment-derived safety barriers

## Question

Can persistent nonvisual environment tracks be converted deterministically into
conservative linear safety barriers that compose unchanged with the accepted
CLF-CBF feedback layer?

## Derivation

For each live tracked contact or proximity relation between body `a` and body
`b` (or the static world when `b=-1`), reconstruct its world normal `n` and use
the lower-confidence gap

`g_lower = gap_mean - confidence_sigma * sqrt(gap_var)`.

Around the observed reference configuration, define

`h(q) = g_lower + n^T[(p_a-p_a0) - (p_b-p_b0)] = bound - A q`.

The corresponding row contains `-n` in body `a`, `+n` in dynamic body `b`, and
zeros elsewhere. Static-world relations contain only `-n`. A negative lower
gap indicates that the conservative safe set is already violated and must cause
the downstream controller to abstain.

## Acceptance gates

1. Reject malformed worlds, confidence levels, tracks, identities, variances,
   and zero normals.
2. Derive one stable, provenance-linked row per live track in deterministic ID
   order; ignore missed tracks explicitly.
3. Reconstruct the conservative gap exactly at the reference configuration.
4. Demonstrate analytic translation semantics in the normal and tangential
   directions for static and dynamic obstacles.
5. Preserve world-frame covariance of barrier values under rigid transforms.
6. Reproduce the equivalent manually supplied Round 300 barrier decision.
7. Drive safe closed-loop feedback using only derived barrier matrices/bounds.
8. Abstain for a deliberately over-conservative negative lower gap.
9. Preserve replay, input isolation, bounded work, and source hashes.
10. Keep derivation and feedback outputs nongranting.

Passing establishes local linear barriers from the declared tracked relations.
It does not establish object shape inference, global collision geometry,
occlusion-complete perception, nonlinear swept-volume safety, delay robustness,
hardware safety, or authority.
