# Round 281 preregistration: multicontact assistance promotion audit

## Decision

Determine whether Round 280's opt-in block-regime seeds are ready to become the
default bounded multicontact search policy.

## Population

Use a deterministic stratified population spanning two, three, four, and five
contacts with full spatial inertia, off-center geometry, external forces and
torques, nonzero gaps, varied stiffness, and varied friction. The active-mode
budget remains exact (`2^n`, at most 32).

## Promotion gates

1. Assistance loses no baseline-certified case and improves total coverage.
2. Assisted certification is at least 95% in every contact-count stratum.
3. All accepted states satisfy the existing joint, gap, cone, dissipation,
   passivity, and energy-identity tolerances.
4. Six- and twelve-sweep policies have no certification disagreement on a
   preregistered subset and agree physically within `2e-6` when both accept.
5. Deterministic nontrivial contact permutations preserve impulses and
   tractions within `2e-6`.
6. Median assisted runtime overhead is at most 3x baseline and p95 overhead is
   at most 6x on paired cases. Timing is engineering evidence, not a universal
   real-time guarantee.
7. One-contact Round 279 and opt-in Round 280 evidence remain hash-frozen.
8. Authority remains nongranting.

Promotion occurs only if every gate passes. Otherwise the feature remains
opt-in and the negative gate is preserved. No threshold will be relaxed after
observing results.
