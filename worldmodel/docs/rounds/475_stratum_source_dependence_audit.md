# Round 475: evidence-stratum source-dependence audit

## Result

PASS. ABI v139 reconstructs the supplied ABI v137 coverage audit from its pooled
certificate, final audits, exact timings, and ABI v136 evidence descriptors, then
requires byte equality before joining ABI v138 source-domain lineage. This prevents an
unrelated provenance collection from being attached to a valid aggregate result.

The focused evidence separates two diagnostic questions:

| Evidence regime | Coverage role | Observations | Lineage records | Unique environments | Unique sessions |
|---|---|---:|---:|---:|---:|
| benign/sticking | most source-concentrated | 2 | 8 | 1 | 1 |
| adverse/sliding | worst coverage | 1 | 4 | 4 | 4 |

The adverse regime remains worst for predictive coverage. The benign regime is most
source-concentrated because its two observations reuse the same environment and session
across eight receipt-lineage records. Neither ordering is allowed to overwrite the
other.

## Verification

- Native C/C++ suite: 142/142 passed.
- Focused ABI v139 verifier: all nine gates passed.
- ABI v137 reconstructs byte-for-byte before any source metric is accepted.
- Per-stratum environment, session, platform, acquisition-domain, device/source,
  configuration, and seed/replay counts are exact.
- Eleven crossed, duplicate, replay-corruption, nonfinite, truth-promoting,
  reserved-field, hidden-tail, and alias attacks reject atomically.
- Repeated analysis is byte-deterministic.
- Installed package version 1.39.0 exposes ABI v139.
- An independent installed-package C consumer configured, compiled, linked, and ran.
- Installed and source ABI v139 headers are byte-identical (SHA-256
  `205438261ECF0D684C706972400A800DDB05D2BDF01B57DE419A6F97ACCEBC67`).

Machine-readable evidence is in
`data/round-475-stratum-source-dependence-audit.json`.

## Claim boundary

This round exposes source concentration and pseudo-replication within supplied
evidence-bound regimes. It does not establish source truth, statistical independence,
adequate diversity, representativeness, confidence, future coverage, robustness to
shift, causal validity, safety, hardware readiness, or execution authority.

