# Round 454 result: held-out conformal coverage audit

## Result

PASS. ABI v118 evaluates one ABI v116 symmetric conformal error bound on a second,
explicitly disjoint audit partition. For supplied audit errors \(s_j\), it computes

\[
c=\sum_{j=1}^{m}\mathbf 1[s_j\le q]
\]

and publishes both the exact integers \((c,m)\) and the canonically reduced empirical
coverage fraction. Equality with the bound is covered. An unsupported ABI v116 rank
propagates as an empty abstention rather than fabricating audit trials.

## Verified gates

- zero, partial, exact-boundary, and full empirical coverage counts;
- canonical reductions \(0/2=0/1\), \(2/4=1/2\), and \(2/2=1/1\);
- audit partition distinct from both training and calibration partitions;
- content-bound ABI v116 identity and common dataset, split, source, sensor,
  embodiment, action-space, axis, and unit context;
- hardware, simulation, and virtual source-type preservation;
- stale hashes, partition reuse, context mismatches, negative/nonfinite errors,
  hidden tails, reserved data, zero identities, malformed receipts, and aliases
  reject atomically;
- deterministic C17 ABI v118, package 1.18.0 metadata, and 121/121 native tests.

## Statistical boundary

ABI v118 establishes exact empirical coverage only on the supplied disjoint audit
sample. It does not construct a confidence interval, prove exchangeability, guarantee
future coverage, authenticate the sample, calibrate a physical sensor, or authorize a
controller, runtime, policy, hardware device, safety decision, or execution.

Evidence: `data/round-454-held-out-conformal-coverage-audit.json`.

