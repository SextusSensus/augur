# Round 402: finite hybrid branch coverage

## Result

**PASS.** ABI v66 validates up to eight alternative ABI v64 transitions from one exact
source event and proves one-dimensional closed-interval guard coverage relative to a
declared bounded event domain.

## Evidence

- every outgoing ABI v64 transition is independently replayed and byte-bound;
- all branches share a byte-identical source certificate and common source mode, event,
  clock, embodiment, state, candidate, and action-space identities;
- `[0, 0.5]` and `[0.5, 1]` cover `[0, 1]` as a closed interval partition;
- `[0, 0.7]` and `[0.3, 1]` expose one positive-width overlap and retain both target
  modes rather than choosing one;
- a reachable gap `(0.4, 0.6)` produces explicit abstention;
- an authentic abstaining possible transition propagates family abstention even when the
  declared guard union covers the domain;
- coverage class is invariant to input order, and singleton-domain coverage is tested;
- overlaps outside the declared domain do not contaminate the in-domain classification;
- duplicate branches, common-identity mismatches, and nonfinite guards fail atomically;
- no runtime activation, hardware approval, command delivery, or execution authority;
- package 0.66 advertises ABI v66; native/C17 suite passes 69/69.

Implementation: `native/worldmodel_hybrid_branch_coverage.cpp`. Verifier:
`experiments/402_hybrid_branch_coverage_harness.py`. Machine receipt:
`data/round-402-hybrid-branch-coverage.json`.

## Mathematical interpretation

For a declared closed interval `X = [a,b]` and supplied closed guards `G_j`, ABI v66
checks `X subseteq union_j G_j` by advancing the maximum connected covered frontier from
`a`. Positive-width pairwise intersections inside `X` are reported as overlap. Contact at
a single partition boundary is not classified as an ambiguous region. All supplied
transition receipts remain in the output certificate.

## Claim boundary

This proves relative coverage only for one supplied scalar event coordinate and at most
eight supplied guards. It does not prove multidimensional or correlated guard coverage,
discover missing modes, establish guard truth, estimate probabilities, resolve overlap,
propagate all successors through later events, validate hardware, deliver commands, or
authorize execution.

