# Round 477: evidence-acquisition deficit manifest

## Result

PASS. ABI v141 converts each non-exploratory ABI v140 abstention into one
machine-readable, proposal-only deficit entry. It independently recomputes every
threshold result and exact deficit from the embedded policy and inherited measurements
before accepting the gate.

The focused manifest contains two distinct diagnoses:

| Regime | Deficit class | Exact output |
|---|---|---|
| benign/sticking | collect more distinct evidence | one environment and one session |
| adverse/sliding | improve or recalibrate model | marginal and simultaneous coverage failures; zero invented source deficits |

Coverage failures are never converted into an unsupported number of additional
sources. Source-diversity failures are never mislabeled as model error. No entry
requests collection or execution.

## Verification

- Native C/C++ suite: 144/144 passed.
- Focused ABI v141 verifier: all nine gates passed.
- One manifest entry is emitted for each abstention and none for a qualified stratum.
- Gate policy, audit, regime keys, exact deficits, inherited results, and both rankings
  remain content-bound.
- Eight altered-deficit, qualified-entry, exploratory, hidden-tail, reserved-field,
  and alias attacks reject atomically.
- Repeated manifest creation is byte-deterministic.
- Installed package version 1.41.0 exposes ABI v141.
- An independent installed-package C consumer configured, compiled, linked, and ran.
- Installed and source ABI v141 headers are byte-identical (SHA-256
  `C205C5540006B401271F2C385EC263A0AF0D8525CA3BF664C7DA627961F71FC2`).

Machine-readable evidence is in
`data/round-477-evidence-acquisition-deficit-manifest.json`.

## Claim boundary

This round faithfully describes why supplied regimes abstained. It does not choose a
collection strategy, authorize experiments or writes, prove that new evidence will
help, establish scientific sufficiency, certify safety, or authorize execution.

