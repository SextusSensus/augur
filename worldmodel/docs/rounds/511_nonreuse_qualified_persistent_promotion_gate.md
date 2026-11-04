# Round 511: non-reuse-qualified persistent promotion gate

## Result

**PASS — ABI v175, package 1.75.0.**

Round 511 composes finite authenticated persistence and immutable-unit non-reuse into
one fail-closed evidence-promotion decision. Promotion eligibility remains a research
evidence status and never becomes controller, hardware, safety, or execution authority.

## Independent blocker semantics

ABI v175 preserves five independent blocker bits: missing persistent closure, late
regression, failed non-reuse policy, missing non-reuse-qualified persistence, and
missing required evidence-layer coverage. Multiple failures remain simultaneously
visible rather than collapsing into a single negative flag.

## Sealed fixture

Task, regime, and embodiment novelty are eligible. Composed novelty has blocker mask
`15`, containing exactly:

```text
not persistent
late regression
non-reuse policy failed
not non-reuse-qualified
```

Its required evidence layers are present, so no false layer-coverage blocker is
added. An all-fresh acquisition control removes the replay blocker but retains the
independent persistence, regression, and qualification failures. Family eligibility
remains false.

## Refusal and abstention evidence

ABI v175 rejects promotion-policy relaxation, policy-row omission or reordering,
novelty-mask substitution, upstream non-reuse-policy changes, cross-run trajectory
substitution, certificate identity replacement, invalid reserved fields, and output
aliasing. Upstream-unavailable evidence and output-capacity insufficiency are distinct
accepted abstentions. Evaluation is byte deterministic.

## Verification evidence

- focused verifier: `PASS`, 9/9 gates
- native regression: `178/178` tests passed
- installed-package consumer: configured, linked, loaded, and ran successfully
- source/installed ABI v175 header SHA-256:
  `EA54D816F6215C7CE1F8F534525E78E0D50CBBB4065A3115413C2E7D6DB721BF`
- machine-readable record:
  `data/round-511-nonreuse-qualified-persistent-promotion-gate.json`

## Claim boundary

This round proves only finite evidence-promotion eligibility under the exact sealed
policies. It does not prove independence, training causality, future persistence,
generalization, safety, controller validity, hardware approval, or execution readiness.

Project completion remains false.
