# Round 506: authenticated novelty-evidence promotion gate

## Result

**PASS — ABI v170, package 1.70.0.**

Round 506 composes ABI v166 held-out evidence, ABI v167 exact statistical
boundaries, ABI v168 source diversity, and ABI v169 trust-relative authentication
into one fail-closed promotion decision.

## Promotion object

For each policy-required novelty stratum:

```text
promotable = statistical_attained
          AND source_diversity_attained
          AND every_endpoint_authenticated.
```

The blocker mask is derived without interpretation:

```text
1 = exact statistical boundary failed
2 = source-diversity policy failed
4 = endpoint authentication failed
```

The policy schema requires mask `7`; omitting any layer is invalid rather than a
weaker but accepted policy.

## Sealed fixture

```text
task novelty:       blocker 0 -> promotable
regime novelty:     blocker 0 -> promotable
embodiment novelty: blocker 7 -> blocked
composed novelty:   blocker 7 -> blocked
```

Failure indices `[2, 3]` remain present, and the family promotion result is
valid-negative.

## Cross-layer and refusal evidence

ABI v170 content-binds every ABI v166-v169 certificate and summary. It requires one
challenge lineage, matching novelty masks, matching stratum counts, and matching
endpoint totals. It rejects policy weakening, omitted or duplicate strata, upstream
result substitution, cross-run identity edits, endpoint-count edits, nonzero
reserved fields, and output aliasing. Upstream unavailability and insufficient
certificate capacity are distinct accepted abstentions. Evaluation is byte
deterministic.

## Verification evidence

- focused verifier: `PASS`, 8/8 gates
- native regression: `173/173` tests passed
- installed-package consumer: configured, linked, loaded, and ran successfully
- source/installed ABI v170 header SHA-256:
  `C7632E8EA1EC1866D3DF075F71B8EC48C54AA2A57F8470CAB2BC1440C0559B14`
- machine-readable record:
  `data/round-506-authenticated-novelty-evidence-promotion-gate.json`

## Claim boundary

This round proves only a fail-closed conjunction over one finite evidence package.
It does not prove arbitrary-environment generalization, general robotics competence,
objective physical truth, safety, controller or hardware approval, policy authority,
or execution authority.

Project completion remains false.
