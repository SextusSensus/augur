# Round 486: evidence-bound minimax scenario-regime coverage

## Result

PASS. ABI v150 connects every abstract scenario column in the exact minimax matrix
to a physical-regime identity recovered from persistent evidence. It independently
content-binds the ABI v149 witness, ABI v148 current action, original loss matrix,
ABI v146 reconstructed context, and the declared correspondence.

The focused fixture contains three scenarios and two recovered physical regimes:

| Quantity | Value |
|---|---:|
| matrix scenarios | 3 |
| mapped scenarios | 3 |
| recovered regimes | 2 |
| covered regimes | 2 |
| scenario multiplicity by regime | `[2, 1]` |

Thus every matrix scenario has exactly one known regime and every recovered regime
has at least one minimax scenario. Embodiment, action space, clock domain,
reconstruction, calibration, final evaluation partition, matrix, current action, and
minimax-result lineage are preserved.

## Verification

- Native C/C++ suite: 153/153 passed.
- Focused ABI v150 verifier: all nine gates passed.
- Incomplete mapping, uncovered regime, upstream minimax abstention, and unavailable
  persistent context produce distinct accepted abstentions.
- Duplicate scenarios, unknown regimes, crossed matrices, altered paired summaries,
  duplicate reconstructed regimes, hidden capacity, reserved fields, crossed content
  identities, and aliases reject atomically.
- Repeated evaluation is byte-deterministic.
- Package version 1.50.0 exposes ABI v150.
- An independent installed-package C consumer configured, compiled, linked, and ran.
- Installed and source ABI v150 headers are byte-identical (SHA-256
  `E31B86101B7F165C870ED2BF0E3E3C26B5A15197DD59D60EDBF980AB50AEC2C1`).

Machine-readable evidence is in
`data/round-486-evidence-bound-minimax-scenario-regime-coverage.json`.

## Claim boundary

Passing proves only finite correspondence coverage over the physical-regime
identities reconstructed from the supplied persistent evidence. It does not prove
that those regimes exhaust the real environment, that a scenario follows the
dynamics of its mapped regime, that matrix losses are true, that causality has been
identified, or that the selected action is safe or authorized for execution.

