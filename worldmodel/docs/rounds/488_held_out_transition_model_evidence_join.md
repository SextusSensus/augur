# Round 488: held-out transition-model evidence join

## Result

PASS. ABI v152 connects every dynamics-model use in the ABI v151 finite transition
set to disjoint final-observation evidence from ABI v133 conformal dynamics audits.
The correspondence key is `(dynamics model, candidate, evidence-backed regime)`.

The focused fixture produced:

| Quantity | Exact value |
|---|---:|
| active transition hypotheses | 9 |
| distinct model/candidate/regime keys | 9 |
| unique final observations per key | 3 |
| simultaneous successes per key | 1 |
| simultaneous observation containment | `1/3` |
| declared minimum | `1/3` |

An observation counts as a simultaneous success only when all continuous channels are
contained and all discrete channels match. Fractions are reduced and compared exactly
without floating-point threshold decisions.

## Verification

- Native C/C++ suite: 155/155 passed.
- Focused ABI v152 verifier: all eight gates passed.
- Incomplete evidence, insufficient audit count, insufficient containment, and
  unavailable transition semantics produce distinct accepted abstentions.
- Unknown keys, duplicate audit references, noncanonical thresholds, partition reuse
  with fitting data, repeated observations, crossed embodiment or horizon lineage,
  altered summaries, hidden identities, reserved fields, and aliases reject atomically.
- Repeated evaluation is byte-deterministic.
- Package version 1.52.0 exposes ABI v152.
- An independent installed-package C consumer configured, compiled, linked, and ran.
- Installed and source ABI v152 headers are byte-identical (SHA-256
  `B1E6E5350023566769C884DAC203D9C511C925C0F53DABA552252E60F5F41FBC`).

Machine-readable evidence is in
`data/round-488-held-out-transition-model-evidence-join.json`.

## Claim boundary

Passing proves only that the finite model uses meet declared held-out observation
count and simultaneous-containment thresholds. It does not prove exchangeability,
future coverage, dynamics truth, loss correctness, causality, real-world regime
completeness, safety, or execution authority.

