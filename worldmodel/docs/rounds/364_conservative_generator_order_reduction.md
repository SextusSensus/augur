# Round 364: conservative generator order reduction

## Result

Accepted: **PASS, 10/10 sealed gates**. Canonical evidence is
`data/round-364-conservative-generator-order-reduction.json`; package 0.34.0 passes
**37/37** native tests.

## Reduction contract

ABI v34 accepts at most eight generators and emits at most four. Inputs already within
the four-generator capacity are copied exactly. Otherwise, it ranks generators using
the dimensionless, caller-declared score

$$
s_i=(g_{Qi}/q_*)^2+(g_{Ji}/j_*)^2,
$$

preserves the two highest ranked named generators, and replaces all discarded
generators by

$$
r_Q=(\sum_i|g_{Qi}|,0)^T,\qquad
r_J=(0,\sum_i|g_{Ji}|)^T.
$$

Larger scores rank first; exact ties select the smaller generator ID. Both scales must
be finite and strictly positive. This normalization is necessary because velocity and
acceleration cannot be added directly in a dimensionally meaningful norm.

## What is preserved and lost

Every discarded-generator corner lies in the two-axis remainder box. The complete
reduced set has the same coordinate interval hull as its source, and the two selected
generators retain their exact IDs and vectors. The price is correlation loss: for a
discarded diagonal generator $(0.3,0.5)^T\xi$, the corner $(0.3,-0.5)^T$ is impossible
for any shared $\xi$, but is admitted by its axis box. The verifier records this loss
instead of hiding it.

The reducer replays the nested ABI v32 physical transaction, binds every source set conservatively to
its cell, frame, units, sensor, contact, partition, and provenance, and publishes fused
evidence only after complete success. Duplicate IDs, invalid remainder IDs, invalid
scales, nonfinite values, capacity errors, and shallow/deep aliases fail atomically.
Hybrid ambiguity remains an abstention.

## Evidence and limitations

The affine hull must contain the cell interval. Exact equality is not required because
an arbitrary pair of IEEE-754 endpoints need not have an exactly representable symmetric
midpoint/radius; outward containment prevents one-ULP false rejection without tolerance.
Exhaustive discarded corners, identity cases, selected generators, deterministic ties,
source permutation, sign representations, 11 negative controls, 32 byte-identical
replays, allocation inspection, package metadata, strict C17/C++17 compilation, and
37 native regressions pass. Timing is empirical only; no WCET claim is made.

Axis boxing depends on the chosen physical coordinates. ABI v34 does not claim optimal
or minimum-volume reduction, preservation of discarded correlations, covariance under
rotations mixing velocity and acceleration, ABI v33 exact-transition preservation,
global trajectory existence, hardware safety, deployment, or execution authority. The
overall project remains open.
