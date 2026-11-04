# Round 380 preregistration: native semantic uncertainty contract

## Objective

Implement ABI v44 for capacity-negotiated exact or explicitly coarsened affine
uncertainty, initially adapting ABI v43's Q/J states while keeping the contract dimension-
generic.

## Gates

1. exact capacity nine maps all ABI v43 sets without semantic loss;
2. exact capacity eight abstains atomically on the nine-axis witness;
3. outward-box capacity four encloses every ABI v43 state;
4. every discarded ID appears exactly once in its receipt;
5. replacement pure-axis radii equal outward sums of discarded coordinates;
6. exact/coarsened/abstained statuses are mutually exclusive;
7. dimension, units, frame, time, sensor, contact, and provenance bind;
8. capacity below dimension, duplicate IDs, invalid policy, nonfinite data, receipt
   inconsistency, evidence, certificate, and alias errors are atomic;
9. source and axis permutation preserve canonical geometry and discarded-ID sets;
10. fixed allocation, deterministic replay, packaging, C17 layout, timing disclosure, and
    non-granting authority.

## Claim boundary

Passing establishes a generic transport and coarsening contract with one two-dimensional
adapter. It does not establish arbitrary coordinate adapters, optimal order reduction,
learned uncertainty, WCET, safety, or deployment.

