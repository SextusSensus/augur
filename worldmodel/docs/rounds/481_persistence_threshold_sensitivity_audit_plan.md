# Round 481 preregistration: persistence-threshold sensitivity audit

## Objective

Evaluate one validated ABI v143 trajectory under every persistence threshold in a
declared contiguous range. Expose whether qualification is robust to stricter
finite-history requirements so a favorable, hand-picked threshold cannot be reported
without its neighboring alternatives.

## Preregistered gates

1. independently validate and content-bind the complete ABI v143 trajectory and its
   paired summary;
2. content-bind one immutable sensitivity policy declaring inclusive minimum and
   maximum suffix thresholds, each between two and the supplied cycle count;
3. require a nonempty contiguous threshold range and evaluate every integer threshold
   exactly once in ascending order;
4. reconstruct an ABI v144 persistence gate for every threshold rather than trusting
   supplied qualification decisions;
5. preserve each per-threshold, per-regime qualification and disposition result;
6. report each regime's strictest passing threshold, number of passing thresholds,
   and whether qualification changes anywhere across the declared range;
7. enforce the monotonicity invariant that increasing the required suffix cannot turn
   an abstained regime into a qualified regime under the same source trace;
8. report collection qualification separately at every threshold and its strictest
   passing threshold, without collapsing partial regime results;
9. reject omitted, duplicated, reordered, altered, or noncontiguous threshold
   evaluations; changed source identities; hidden results; reserved fields; and
   aliases atomically;
10. expose deterministic C17 ABI v145 while denying threshold optimality, convergence,
    permanent future closure, causal improvement, independence, representativeness,
    generalization, model adequacy, safety, collection authority, and execution
    authority.

## Claim boundary

Passing will characterize sensitivity to declared finite-history thresholds. It will
not select a scientifically optimal threshold or predict qualification under future
observations or deployment shift.
