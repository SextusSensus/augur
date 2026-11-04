# Round 497 preregistration: exact coverage-floor significance sensitivity audit

## Objective

Determine how ABI v160's finite-grid coverage floor changes across one completely
presealed, ordered family of significance levels. The audit will expose the
sensitivity of the reported floor to the chosen `delta` without choosing a
favorable confidence level after seeing the results.

## Mathematical invariant

For fixed `C`, `N`, and grid point `p`, the exact test passes when

```text
P_p[X >= C] <= delta.
```

Therefore, for strictly increasing significance levels
`delta_0 < delta_1 < ... < delta_(K-1)`, the set of passing grid points cannot
shrink. The selected finite-grid floors must satisfy

```text
floor(delta_0) <= floor(delta_1) <= ... <= floor(delta_(K-1)),
```

where a no-pass result is retained explicitly and ordered below any selected grid
point. This is a deterministic property of the sealed calculations, not evidence
that any significance level is scientifically preferable.

## Required ABI resolution

ABI v161 will consume the same content-bound ABI v158 replication evidence and ABI
v160 grid semantics, plus one sealed ordered array of canonical rational
significance levels. It will independently reproduce the exact integer tail
comparison for every `(delta, grid point)` pair and preserve the full matrix.

The role of every significance level will be
`presealed_sensitivity_candidate`. No result may be promoted as a primary endpoint,
and the audit must not imply a multiple-testing correction that was not performed.

## Preregistered gates

1. content-bind the replication certificate and summary, selected stratum, complete
   grid, complete delta family, roles, identities, and sealing identity before any
   evaluation;
2. require unique, strictly increasing canonical rational deltas in `(0,1)` and a
   unique, strictly increasing canonical rational floor grid in `(0,1)`;
3. evaluate every Cartesian-product cell with ABI v160's exact integer binomial-tail
   semantics and preserve its numerator, denominator, and decision;
4. reproduce the independently calculated selected floor or explicit no-pass state
   for every delta;
5. require pointwise pass decisions to be nondecreasing as delta increases and each
   delta's grid decisions to be a passing prefix followed by a failing suffix;
6. require selected floors to be nondecreasing as delta increases;
7. reject skipped cells, reordered or edited families, duplicate values, wrong
   roles, direction changes, identity mismatch, hidden fields, overflow, and aliasing;
8. return distinct accepted abstentions for unavailable evidence, insufficient
   trials, universal no-pass, and arithmetic-capacity insufficiency;
9. prove byte-deterministic output under repeated evaluation;
10. expose deterministic C17 ABI v161 while denying primary-endpoint selection,
    multiplicity control, sampling assumptions, continuous optimality, future
    coverage, transport, causality, safety, hardware, controller, policy, and
    execution authority.

## Planned fixture

Use the Round 496 counts and grid with the sealed ordered delta family
`[1/32, 1/2, 3/4]`. The independent oracle must calculate the complete exact
decision matrix before native results are accepted. The values are selected to
exercise a no-pass state and at least two distinct selected floors.

## Claim boundary

Passing will establish a deterministic sensitivity curve over only the sealed
finite delta family and sealed finite floor grid. It will not choose a statistically
appropriate delta, correct for multiple testing, validate sampling assumptions, or
authorize deployment or physical action.
