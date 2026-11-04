# Round 481: persistence-threshold sensitivity audit

## Result

PASS. ABI v145 evaluates every integer persistence threshold in a declared contiguous
range by reconstructing ABI v144 gates. It preserves the complete
threshold-by-regime matrix and verifies that qualification cannot increase as the
required suffix becomes stricter.

For the focused four-cycle, two-regime history:

| Threshold | Regime 1 | Regime 2 | Collection |
|---:|---:|---:|---:|
| 2 | qualified | qualified | qualified |
| 3 | qualified | qualified | qualified |
| 4 | abstained | abstained | abstained |

Both regimes are threshold-sensitive, their strictest passing threshold is 3, and
each qualification vector is exactly `[1, 1, 0]`. Separate histories exercise the
always-qualified and never-qualified boundaries.

## Verification

- Native C/C++ suite: 148/148 passed.
- Focused ABI v145 verifier: all eleven gates passed.
- Thresholds 2, 3, and 4 are evaluated once, contiguously, and in ascending order.
- Every matrix column is produced by an actual ABI v144 reconstruction and its
  certificate identity is retained.
- Per-regime passing counts, strictest passing thresholds, change counts, suffixes,
  and dispositions are preserved.
- Per-regime and collection qualification satisfy (Q(k+1) \le Q(k)).
- Invalid ranges, changed identities, mismatched summaries, altered traces, hidden
  regimes, policy mutations, reserved fields, and aliases reject atomically.
- Repeated evaluation is byte-deterministic.
- Installed package version 1.45.0 exposes ABI v145.
- An independent installed-package C consumer configured, compiled, linked, and ran.
- Installed and source ABI v145 headers are byte-identical (SHA-256
  `EE104BE5DC71F8B8E4F6F8819125D100584B4D45E8F0A19B0B1AE4B9B96D462B`).

Machine-readable evidence is in
`data/round-481-persistence-threshold-sensitivity-audit.json`.

## Claim boundary

The strictest passing threshold is descriptive, not scientifically optimal. This
round does not prove convergence, permanent closure, causal improvement,
independence, representativeness, future stability, generalization, model adequacy,
safety, collection authority, hardware approval, or execution authority.

