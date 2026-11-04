# Round 456 preregistration: simultaneous per-axis coverage lower bound

## Objective

Convert ABI v119 per-axis audit counts into conservative one-sided Hoeffding lower
bounds while retaining every axis separately. Use a declared family failure probability
\(\delta\in(0,1)\) and Bonferroni allocation \(\delta/d\) across \(d\) axes:

\[
L_i=\max\!\left(0,\frac{c_i}{m_i}-
\sqrt{\frac{\log(d/\delta)}{2m_i}}\right).
\]

Conditional on IID Bernoulli coverage indicators within each axis, the union bound gives
simultaneous marginal statements \(p_i\ge L_i\) for all supplied axes with probability
at least \(1-\delta\). Cross-axis independence is not required.

## Preregistered gates

1. reproduce analytic zero-clipping, unequal-sample, monotonic-success, monotonic-sample,
   and multi-axis Bonferroni cases within a declared floating-point tolerance;
2. require a canonical exact rational \(\delta\), a nonzero assumption-declaration ID,
   and content-bound ABI v119 lineage;
3. preserve all per-axis counts and bounds and select the minimum lower-bound axis with
   deterministic axis-ID tie-breaking;
4. reject noncanonical/out-of-range \(\delta\), absent assumption lineage, malformed or
   stale ABI v119 receipts, nonfinite arithmetic, hidden tails, reserved data, and aliases;
5. propagate ABI v119 abstention rather than manufacturing a statistical bound;
6. expose deterministic C17 ABI v120 and explicitly distinguish a conditional theorem
   from proof that IID sampling, sensor truth, deployment safety, or execution holds.

## Claim boundary

Passing will establish a correctly computed finite-sample simultaneous lower confidence
bound conditional on the declared within-axis IID Bernoulli assumption. The receipt will
record that assumption but cannot prove it. It will not establish joint trajectory
coverage, distribution-shift robustness, sensor calibration, hardware safety, policy
authority, or permission to execute actions.

