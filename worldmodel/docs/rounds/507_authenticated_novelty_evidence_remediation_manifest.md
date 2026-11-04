# Round 507: authenticated novelty-evidence remediation manifest

## Result

**PASS — ABI v171, package 1.71.0.**

Round 507 converts ABI v170 promotion blockers into exact evidence deficits derived
from content-bound statistical, source-diversity, authentication, and policy inputs.
It provides a self-service evidence target without changing model code or granting
permission to collect data or train.

## Deficit object

For every novelty stratum, ABI v171 derives nonnegative integer deficits:

```text
success deficit = max(0, exact boundary - observed successes)
domain deficit  = max(0, required domains - observed domains)
session deficit = max(0, required sessions - observed sessions)
auth deficit    = endpoint count - authenticated endpoint count
```

An unresolved dependence policy is carried separately. Every ABI v170 blocker must
be explained by its corresponding nonzero deficit or policy flag, and every deficit
must correspond to a blocker. Promotable strata remain in the manifest with zeros.

## Sealed fixture

```text
task novelty:       [0 successes, 0 domains, 0 sessions, 0 receipts]
regime novelty:     [0, 0, 0, 0]
embodiment novelty: [1, 1, 1, 1]
composed novelty:   [2, 2, 2, 1]
```

Deficit indices `[2, 3]` remain canonical. The fixed-size row array has remediation
manifest identity `15172739318506753761`.

## Refusal evidence

ABI v171 rejects post-result diversity-plan weakening, stratum omission, edited
success/domain/session/authentication counts, edited blocker masks, cross-layer
identity changes, expected-plan substitution, nonzero reserved fields, and output
aliasing. Upstream unavailability and capacity insufficiency are distinct accepted
abstentions. Output and remediation identity are deterministic.

## Verification evidence

- focused verifier: `PASS`, 8/8 gates
- native regression: `174/174` tests passed
- installed-package consumer: configured, linked, loaded, and ran successfully
- source/installed ABI v171 header SHA-256:
  `3D477E759FFFF6854DDBEB8538CC545E6CE9FB3DA2AA5BE2E5A9BFED4A9CCBC0`
- machine-readable record:
  `data/round-507-authenticated-novelty-evidence-remediation-manifest.json`

## Claim boundary

This round proves deterministic deficit accounting only. It does not authorize data
acquisition or training and does not prove training success, evidence feasibility,
generalization, safety, or execution authority.

Project completion remains false.
