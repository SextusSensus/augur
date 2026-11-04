# Round 456 result: simultaneous per-axis coverage lower bound

## Result

PASS. ABI v120 converts ABI v119 per-axis held-out counts into one-sided Hoeffding
lower bounds with Bonferroni family correction:

\[
L_i=\max\!\left(0,\frac{c_i}{m_i}-
\sqrt{\frac{\log(d/\delta)}{2m_i}}\right).
\]

It retains every axis separately and selects the minimum lower bound. The family
failure probability is supplied as a canonical exact rational. A nonzero declaration
identity and evidence hash explicitly record the within-axis IID Bernoulli assumption.

## Verified gates

- agreement with independently calculated analytic values;
- correct clipping at zero and deterministic axis-ID ties;
- increasing the successes at fixed trials cannot reduce the lower bound;
- increasing trials at a fixed empirical rate increases the lower bound;
- a two-axis Bonferroni statement is more conservative than its single-axis analogue;
- upstream abstention produces no statistical bound;
- noncanonical or invalid failure probabilities, absent assumption lineage, stale
  hashes, malformed receipts and arithmetic, hidden tails, reserved data, and aliases
  reject atomically;
- the receipt marks IID as assumed but not proven and correctly states that cross-axis
  independence is unnecessary for the union bound;
- deterministic C17 ABI v120, package 1.20.0 metadata, and 123/123 native tests.

## Statistical boundary

The simultaneous marginal statement is mathematically valid conditional on IID
Bernoulli coverage indicators within each axis. ABI v120 records but cannot establish
that premise. It proves neither robustness to distribution shift nor joint trajectory
coverage, sensor calibration, hardware safety, policy authority, or execution authority.

Evidence: `data/round-456-simultaneous-coverage-lower-bound.json`.

