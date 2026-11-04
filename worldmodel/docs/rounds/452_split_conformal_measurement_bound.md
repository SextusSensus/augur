# Round 452 result: split-conformal measurement bound

## Result

PASS. ABI v116 derives a symmetric single-axis measurement-error bound from canonical
sorted held-out absolute errors. With reduced rational miscoverage \(\alpha\), it computes

\[
k=\left\lceil\frac{(n+1)(d-a)}{d}\right\rceil,
\qquad \alpha=a/d,
\]

using checked integer arithmetic. If \(k\le n\), the bound is the (k)-th order
statistic; otherwise the receipt abstains because the requested finite-sample level is
unsupported.

## Verified gates

- standard order statistics, tied scores, exact supported boundary, and unsupported rank;
- canonical reduced rational \(\alpha\), sorted finite nonnegative scores, and zero tails;
- disjoint declared training and calibration partitions;
- hardware, simulation, and virtual-experience source preservation;
- dataset, split, partition, sensor, embodiment, action-space, axis, and unit identities;
- atomic rejection of invalid sorting/scores/rationals, overlapping partitions, integer
  overflow, hidden tails, reserved data, zero IDs, and aliases;
- deterministic C17 ABI v116, package 1.16.0 metadata, and 119/119 native tests.

## Statistical boundary

ABI v116 proves the rank computation for supplied held-out scores. It does not prove
exchangeability, split honesty, dataset quality, universal coverage, or physical sensor
calibration. All controller, runtime, hardware, execution, policy, and safety authority
remains false.

Evidence: `data/round-452-split-conformal-measurement-bound.json`.

