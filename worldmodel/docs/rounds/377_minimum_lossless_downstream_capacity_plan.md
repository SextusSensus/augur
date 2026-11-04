# Round 377 preregistration: minimum lossless downstream capacity

## Question

What is the minimum correlated-generator capacity required to project every frozen ABI
v42 set downstream with exactly zero representation loss while preserving generator
identity and all transition certificates?

## Hypothesis

For an exact identity-preserving projection with no new physical correlation, the minimum
capacity equals the maximum number of nonzero, distinct source axes required by any ABI
v42 set. The frozen construction is expected to require eight slots, but this number must
be derived rather than selected from the current upstream constant.

## Method

1. Canonicalize each ABI v42 generator as a full Q/J vector with its dynamical ID.
2. Remove only exact zero vectors; do not merge collinear axes with different IDs because
   that would erase correlation identity across transitions.
3. Compute a lower bound from the largest number of simultaneously required distinct
   nonzero IDs.
4. Construct exact projections at capacities four through eight.
5. Replay transition matching and ABI v36-style representation accounting for every
   capacity.
6. Verify that the first zero-loss capacity agrees with the lower bound.

## Gates

1. every nonzero ABI v42 generator is accounted for exactly once;
2. the lower-bound argument is explicit and machine checked;
3. capacities below the claimed minimum fail on a named witness set;
4. the claimed capacity exactly reproduces every source vector and ID;
5. all seven transitions remain certified;
6. all nine representation metrics are exactly zero;
7. results are invariant to cell storage and generator enumeration;
8. curvature, slack, and compatible-merge semantics remain distinguishable;
9. no interval, threshold, scale, provenance, or authority field changes;
10. the result remains an audit and does not authorize an ABI expansion before review.

## Decision rule

Pass only if the constructive upper bound and identity-count lower bound meet at the same
capacity. If they do not, investigate a more compact exact representation rather than
rounding the capacity upward without explanation.

