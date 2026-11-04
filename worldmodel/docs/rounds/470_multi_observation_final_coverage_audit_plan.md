# Round 470 preregistration: multi-observation final-coverage audit

## Objective

Aggregate a finite canonical collection of ABI v133 final-partition audits into exact
per-channel and observation-level empirical coverage evidence. Verify that every final
observation is unique and absent from the shared fitting/calibration evidence while
keeping descriptive coverage separate from probabilistic future-coverage claims.

## Preregistered gates

1. independently validate and content-bind every ABI v133 final audit before reading
   its measurements;
2. require all audits to share one ABI v132 calibration identity and one canonical raw
   calibration-collection identity;
3. reject duplicate final audit identities, final observation identities, and any
   final observation reused from fitting or calibration evidence;
4. require compatible physical schema, units, embodiment, action space, clock scale,
   exact horizon, and fitting/calibration/final partition identities;
5. aggregate exact contained, partial, disjoint, discrete-match, and discrete-mismatch
   counts per channel and across all observations;
6. count observation-level simultaneous containment separately: one observation counts
   only when every continuous channel is contained;
7. report canonical reduced marginal and simultaneous empirical fractions with their
   integer numerators, denominators, channel counts, and observation counts;
8. preserve deterministic summation order and finite per-channel nominal-error
   summaries without silently dropping failed channels or observations;
9. reject mixed calibration lineage, duplicates, partition reuse, crossed schema,
   malformed counts, nonfinite arithmetic, hidden tails, reserved fields, and aliases
   atomically;
10. expose deterministic C17 ABI v134 while denying observed/proven exchangeability,
    statistical confidence bounds, repeated future coverage, distribution-shift
    robustness, causal identification, model adequacy, safety, hardware approval, and
    execution authority.

## Claim boundary

Passing will provide exact descriptive marginal and simultaneous frequencies for a
finite supplied final set. It will not turn those frequencies into a confidence bound
or future-coverage guarantee, and it will not validate the exchangeability assumption.
