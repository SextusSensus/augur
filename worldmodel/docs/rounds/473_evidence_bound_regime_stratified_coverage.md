# Round 473: evidence-bound regime-stratified coverage

## Result

PASS. ABI v137 pairs every ABI v133 final dynamics audit with exactly one ABI v136
evidence-bound physical-regime descriptor and forms coverage strata exclusively from
the evidence-derived regime keys. A declared key is retained only for an explicit
agreement/disagreement count; it cannot select the stratum.

The focused collection contains two evidence-bound regimes:

| Regime | Observations | Marginal containment | Simultaneous containment |
|---|---:|---:|---:|
| sticking, friction 0.5-0.7, payload 1-2 kg, disturbance 0-1 N | 2 | 29/34 | 1/2 |
| sliding, friction 0.1-0.2, payload 3-4 kg, disturbance 5-8 N | 1 | 5/17 | 0/1 |

The sliding, low-friction, high-payload, high-disturbance stratum is worst under the
frozen ordering. Two declared keys agree with their evidence keys and one deliberately
disagrees; the mismatch is reported without changing grouping or pooled arithmetic.

## Verification

- Native C/C++ suite: 140/140 passed.
- Focused ABI v137 verifier: all nine gates passed.
- Exact per-stratum marginal and simultaneous fractions match independent
  recomputation and sum back to the pooled ABI v134 result.
- Sixteen crossed, missing, duplicate, malformed, truth-promoting, reserved-field,
  and alias cases reject atomically.
- Repeated analysis is byte-deterministic.
- Installed package version 1.37.0 exposes ABI v137.
- An independent installed-package C consumer configured, compiled, linked, and ran.
- Installed and source ABI v137 headers are byte-identical (SHA-256
  `D2623014B4E5A8E70C7F303BFE26FBB181AC4DB470BF8982119B0F2CFA00DD54`).

Machine-readable evidence is in
`data/round-473-evidence-bound-regime-stratified-coverage.json`.

## Claim boundary

This round proves deterministic descriptive stratification by compatible supplied
evidence-bound keys. It does not prove evidence-source truth, environmental
completeness, representative sampling, independence, exchangeability, confidence,
future coverage, robustness to shift, causal validity, model adequacy, safety,
hardware readiness, or execution authority.

