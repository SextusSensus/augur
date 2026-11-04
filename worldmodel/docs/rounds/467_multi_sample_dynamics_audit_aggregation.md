# Round 467: multi-sample dynamics-audit aggregation

## Result

PASS. ABI v131 aggregates a finite, canonical collection of ABI v130 held-out
dynamics-prediction audits. Every audit remains paired with its exact timing receipt,
so the aggregate independently verifies physical schema, dataset and partition lineage,
embodiment, action space, clock domain and scale, and exact prediction horizon.

The focused collection contains three audits over 17 continuous channels and one
discrete channel. Across 51 continuous observations it records

\[
N_c=27,\qquad N_p=4,\qquad N_d=20,
\]

and therefore the reduced empirical containment fraction

\[
\widehat C_{\mathrm{micro}}=\frac{27}{51}=\frac{9}{17}.
\]

Two discrete predictions match and one mismatches. Per-channel observation counts,
relation counts, absolute-error sums, mean absolute errors, and empirical containment
are retained. Micro averages across observations and macro averages across audits are
reported as distinct fields even where this equal-schema fixture makes them numerically
equal.

## Evidence discipline

- Audit and timing identities must be supplied completely, with zero hidden tails.
- Inputs use strictly increasing audit content identities as a deterministic summation
  order.
- Duplicate audits and duplicate observation identities reject.
- An evaluation observation cannot equal any supplied training-transition identity.
- Mixed datasets, partitions, physical schemas, units, embodiments, action spaces,
  clocks, clock scales, or horizons reject rather than being silently pooled.
- Count inconsistencies, forged errors, nonfinite arithmetic, malformed status,
  reserved fields, and aliases reject atomically.

## Verification

- Native C/C++ suite: 134/134 passed.
- Focused ABI v131 verifier: all nine gates passed.
- Exact fixture totals: 27 contained, four partial, 20 disjoint, two discrete matches,
  and one discrete mismatch.
- Eighteen adversarial refusal cases preserve both output buffers.
- Installed package version 1.31.0 exposes ABI v131 to a strict C17 consumer.
- Installed and source ABI v131 headers are byte-identical (SHA-256
  `A99040EF19E7427D9C6ECFB8B46D05DE1E715B95E68ECE0ACF5382921C20EF99`).

Machine-readable evidence is in
`data/round-467-multi-sample-dynamics-audit-aggregation.json`.

## Claim boundary

These are exact descriptive statistics for a supplied finite collection. Canonical
ordering and duplicate rejection prevent some forms of accidental inflation, but they
do not prove that data collection was independent, IID, exchangeable, or
representative. The aggregate establishes no confidence bound, future coverage,
calibration, causal identification, model adequacy, generalization, safety, hardware
readiness, or execution authority.
