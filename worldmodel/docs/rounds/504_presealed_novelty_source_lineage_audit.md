# Round 504: presealed novelty source-lineage audit

## Result

**PASS — ABI v168, package 1.68.0.**

Round 504 binds every held-out endpoint to a sealed source domain, acquisition
session, generator seed, parent dataset, embodiment instance, and source-attestation
identity. It detects declared pseudo-replication without removing correlated
outcomes or claiming that identifiers alone prove independence.

## Scientific object

For every novelty stratum, ABI v168 calculates exact distinct-domain and
distinct-session counts, maximum multiplicities, and repeated seed, parent, and
embodiment-instance counts. It then applies the preregistered diversity minima and
dependence policy:

```text
diversity_attained =
    distinct_domains >= required_domains
AND distinct_sessions >= required_sessions
AND declared_repeat_policy_satisfied.
```

All sixteen ABI v166 endpoints must appear exactly once and their novelty masks and
endpoint IDs must agree with upstream evidence. ABI v167 observed stratum totals
must equal the lineage-manifest totals.

## Sealed fixture

```text
task novelty:       4 domains, 4 sessions, max multiplicity 1 -> attained
regime novelty:     4 domains, 4 sessions, max multiplicity 1 -> attained
embodiment novelty: 3 domains, 3 sessions, max multiplicity 2 -> failed
composed novelty:   2 domains, 2 sessions, max multiplicity 3 -> failed
```

Failure indices `[2, 3]` remain explicit and every outcome remains present.

## Refusal evidence

ABI v168 rejects source substitutions after sealing, duplicate endpoint or
attestation identities, endpoint omission, row reordering, hidden lineage, policy
changes, duplicate plan masks, edited ABI v166/167 evidence, nonzero reserved
fields, and output aliasing. Upstream unavailability and output-capacity
insufficiency are distinct accepted abstentions. Evaluation is byte deterministic.

## Verification evidence

- focused verifier: `PASS`, 8/8 gates
- native regression: `171/171` tests passed
- installed-package consumer: configured, linked, loaded, and ran successfully
- source/installed ABI v168 header SHA-256:
  `53FBF2173E1DF0CBB618BE20745B734A696BE6C46E467466FD54BD30429DE4E1`
- machine-readable record:
  `data/round-504-presealed-novelty-source-lineage-audit.json`

## Claim boundary

This round proves declared source-lineage completeness and policy-relative
diversity. It does not authenticate source identifiers or prove stochastic
independence, identical distribution, source representativeness,
arbitrary-environment generalization, safety, or execution authority.

Project completion remains false.
