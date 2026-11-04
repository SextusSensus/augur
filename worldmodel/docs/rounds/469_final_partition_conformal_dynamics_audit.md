# Round 469: final-partition conformal dynamics audit

## Result

PASS. ABI v133 evaluates one ABI v132 conformally inflated dynamics prediction against
one physical-state observation from the reserved final-evaluation partition. The audit
reconstructs the full provenance join across calibration, original prediction, anchor
transition, final observation, exact timing, non-reuse witness, and the canonical raw
calibration-audit collection.

The focused final observation deliberately produces 12 contained, three partially
overlapping, and two disjoint continuous intervals, plus one discrete contact mismatch.
Its exact single-observation containment fraction is

\[
\widehat C_{\mathrm{final}}=\frac{12}{17}.
\]

Continuous signed and absolute nominal errors use the unchanged predicted nominal.
Discrete contact state receives only match/mismatch semantics and no fabricated
continuous error.

## Non-reuse evidence

The non-reuse witness is not accepted as a standalone declaration. ABI v133 also takes
the original canonical calibration-audit array, recomputes its collection identity,
matches it to ABI v132, verifies canonical order and fitting/calibration partitions,
and checks that the final observation identity appears in neither calibration
observations nor calibration transitions.

The final snapshot's audit partition must equal ABI v132's reserved final partition.
Exact timing binds the original prediction identity, the ABI v128 transition after-tick,
the final observation tick, the clock scale, and the reduced horizon duration.

## Verification

- Native C/C++ suite: 136/136 passed.
- Focused ABI v133 verifier: all nine gates passed.
- Exact result: 12 contained, three partial, two disjoint, one discrete mismatch.
- Thirty-one adversarial partition-reuse, missing-witness, crossed-lineage, malformed,
  nonfinite, hidden-tail, collection, and alias cases reject atomically.
- Installed package version 1.33.0 exposes ABI v133 to a strict C17 consumer.
- Installed and source ABI v133 headers are byte-identical (SHA-256
  `3F74EA02E8C89089953EF1D9CE451C3F0D32F643217536222BA64B94B0B36DB1`).

Machine-readable evidence is in
`data/round-469-final-partition-conformal-dynamics-audit.json`.

## Claim boundary

This is one untouched final-partition observation, not a repeated-sample coverage
experiment. It neither observes nor proves exchangeability and establishes no future
coverage rate, simultaneous multichannel coverage, robustness to distribution shift,
causal identification, model adequacy, safety, hardware readiness, or execution
authority.
