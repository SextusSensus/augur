# Round 471: declared physical-regime stratified coverage

## Result

PASS. ABI v135 stratifies a finite collection of ABI v133 final audits by canonical,
nonvisual physical-regime keys. Each key contains contact mode plus dimensioned
intervals for friction coefficient, payload mass, and disturbance-force magnitude.
Descriptor provenance and final-audit binding remain outside the key, allowing multiple
observations to share one exact regime without losing their individual lineage.

The focused evidence contains two declared regimes:

| Regime | Observations | Marginal containment | Simultaneous containment |
|---|---:|---:|---:|
| sticking, friction 0.5–0.7, payload 1–2 kg, disturbance 0–1 N | 2 | 29/34 | 1/2 |
| sliding, friction 0.1–0.2, payload 3–4 kg, disturbance 5–8 N | 1 | 5/17 | 0/1 |

The second regime is selected as worst by the preregistered lexicographic order: lower
simultaneous containment, then lower marginal containment, then higher mean absolute
error, then canonical key identity. This exposes a concentrated environmental weakness
that the pooled 34/51 result alone obscures.

## Descriptor contract

- Friction coefficient uses a dimensionless unit and a finite nonnegative interval.
- Payload uses kilograms and a finite nonnegative interval.
- Disturbance magnitude uses newtons and a finite nonnegative interval.
- Contact mode is one of free, sticking, sliding, or intermittent.
- Every descriptor binds one final-audit content identity and its exact regime-key
  content identity.
- Assignment must be declared outcome-blind; the descriptor structure contains no
  prediction-error or containment fields from which to derive a label.
- `descriptor_truth_proven` remains false.

## Verification

- Native C/C++ suite: 138/138 passed.
- Focused ABI v135 verifier: all ten gates passed.
- Exact per-regime marginal and simultaneous fractions match independent recomputation.
- Twenty-three descriptor, unit, bound, lineage, pooled-result, duplicate, nonfinite,
  reserved, and alias attacks reject atomically.
- Installed package version 1.35.0 exposes ABI v135 to a strict C17 consumer.
- Installed and source ABI v135 headers are byte-identical (SHA-256
  `467D5C7083567313817B005FACCF240F02D8090CE9523598598393A18B38F930`).

Machine-readable evidence is in
`data/round-471-declared-physical-regime-stratified-coverage.json`.

## Claim boundary

The result demonstrates descriptive differences between supplied declarations. It does
not prove descriptor truth, representative environmental coverage, exchangeability,
confidence, future coverage, robustness to shift, causal identification, model
adequacy, safety, hardware readiness, or execution authority.
