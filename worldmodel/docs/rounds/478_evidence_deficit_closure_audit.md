# Round 478: evidence-deficit closure audit

## Result

PASS. ABI v142 replays the prior ABI v141 manifest byte-for-byte, validates both prior
and later ABI v140 gates through the manifest validator, and requires identical policy
bytes and evidence-derived regime-key sets before comparison.

The focused later audit produces:

| Regime | Prior state | Later state | Classification |
|---|---|---|---|
| benign/sticking | source-deficit sum 2; abstained | source-deficit sum 0; qualified | closed |
| adverse/sliding | two coverage failures; abstained | one coverage failure; abstained | improved but open |

Separate fixtures classify identical gates as unchanged and a worsened coverage gate
as regressed. The audit records change without attributing it to an intervention.

## Verification

- Native C/C++ suite: 145/145 passed.
- Focused ABI v142 verifier: all eleven gates passed.
- Prior manifest replay, later-gate validation, policy equality, and regime-key-set
  equality are mandatory.
- Closed, improved-but-open, unchanged, and regressed classifications are exercised.
- Seven changed-policy, changed-key, altered-manifest, exploratory, hidden-tail,
  reserved-field, and alias attacks reject atomically.
- Repeated comparison is byte-deterministic.
- Installed package version 1.42.0 exposes ABI v142.
- An independent installed-package C consumer configured, compiled, linked, and ran.
- Installed and source ABI v142 headers are byte-identical (SHA-256
  `55F6BE170429677693F9E18B4C379422A80F6A1933DDC56C146CDF4F558164F6`).

Machine-readable evidence is in
`data/round-478-evidence-deficit-closure-audit.json`.

## Claim boundary

This round shows how declared deficits changed between compatible supplied audits. It
does not prove intervention causality, source truth, independence, representativeness,
generalization, model adequacy, safety, collection authority, or execution authority.

