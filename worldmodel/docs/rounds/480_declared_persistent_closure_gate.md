# Round 480: declared persistent-closure gate

## Result

PASS. ABI v144 independently recomputes a validated ABI v143 trajectory certificate,
checks its paired summary, and applies a content-bound finite-history persistence
policy. The policy requires an uninterrupted qualified suffix of two supplied cycles
and forbids any observed reopening.

For the focused three-cycle history:

| Regime | Latest suffix | Result | Disposition |
|---|---:|---|---|
| benign/sticking | 2 qualified cycles | qualified | persistently qualified in supplied history |
| adverse/sliding | 0 qualified cycles | abstained | never qualified |

Separate sealed histories exercise qualified-too-recently, reopened, regressed, and
oscillating dispositions. Collection qualification remains false because one of two
regimes abstains.

## Verification

- Native C/C++ suite: 147/147 passed.
- Focused ABI v144 verifier: all ten gates passed.
- ABI v143 metrics, classifications, counts, active identities, hidden capacity, and
  authority-denial fields are independently recomputed or validated.
- The paired ABI v143 summary must match the source certificate exactly.
- The persistence policy, source trajectory, original source-diversity policy, cycle
  count, and regime keys are retained and content-bound.
- Altered identities, summaries, trace metrics, hidden cycles, hidden regimes,
  impossible thresholds, policy fields, reserved fields, and aliases reject
  atomically.
- Repeated evaluation is byte-deterministic.
- Installed package version 1.44.0 exposes ABI v144.
- An independent installed-package C consumer configured, compiled, linked, and ran.
- Installed and source ABI v144 headers are byte-identical (SHA-256
  `AFDE011CBF019E23B0CAB11686089DB490F618AACF4508640006116E21748C8D`).

Machine-readable evidence is in
`data/round-480-declared-persistent-closure-gate.json`.

## Claim boundary

Qualification describes only an uninterrupted suffix in the supplied finite history.
It does not prove convergence, permanent closure, causal improvement, independence,
representativeness, future stability, generalization, model adequacy, safety,
collection authority, hardware approval, or execution authority.

