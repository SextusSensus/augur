# Round 282: non-enumerative contact operator

## Result

**PASS — 10/10 sealed gates. Research operator accepted; body integration not
yet accepted.**

The solver represents all normal complementarity conditions with the
Fischer-Burmeister function and all tangential constitutive conditions with
radial-return projection. It solves one residual system of dimension `3n` and
enumerates zero active masks.

## Evidence

Eight independently constructed mixed inactive/stick/slip problems certify at
each size: 8, 16, 32, and 64 contacts (`32/32` total).

- Maximum certificate residual: `7.36e-11`.
- Normal-impulse recovery error: `7.36e-11`.
- Elastic-state recovery error: `1.08e-10`.
- Contact-permutation error: `1.62e-11`.
- Maximum individual runtime: `2.24 s`.
- Median runtime at 8/16/32/64 contacts:
  `0.032 / 0.116 / 0.432 / 1.784 s`.
- Active masks enumerated: zero.

A strongly dense-coupled case limited to one nonlinear evaluation safely
abstains and returns no impulses or elastic state.

## Interpretation

This removes exponential *candidate enumeration* from the operator formulation.
It does not prove polynomial iteration complexity: nonlinear least-squares may
still require problem-dependent work and can fail under stronger coupling.

## Next boundary

The operator must be coupled to rigid-body assembly, momentum and gap updates,
energy certification, bounded fallback policy, and comparison with the promoted
active-set solver on overlapping small problems before it may advance bodies.
