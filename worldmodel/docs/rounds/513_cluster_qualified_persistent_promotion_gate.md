# Round 513: cluster-qualified persistent promotion gate

## Result

**PASS — ABI v177, package 1.77.0.**

Round 513 makes declared dependence-cluster sufficiency a mandatory condition for
persistent, non-reused evidence promotion. The promotion and cluster audits must bind
the exact same non-reuse certificate and audit, preventing cross-run evidence joins.

## Independent blocker composition

ABI v177 preserves all five ABI v175 blockers and shifts the seven ABI v176 cluster
axis blockers into distinct higher bits. It reports upstream-only, cluster-only, and
simultaneous failures separately instead of replacing one failure with another.

## Falsification fixtures

The composed-novelty replay fixture retains upstream blocker mask `15` and cluster
axis mask `48` for shared parent-dataset and generator-process clusters, producing
combined mask `1551`.

A separate task-novelty fixture passes the upstream persistence/non-reuse promotion
gate but shares one parent dataset. It is blocked solely by parent-dataset axis bit
`16`, represented as combined promotion mask `512`. Thus cluster dependence can
independently overturn an otherwise favorable promotion decision.

## Refusal and abstention evidence

ABI v177 rejects cross-run identity substitution, upstream result or policy-output
mutation, novelty-mask substitution, invalid reserved fields, and output aliasing.
It also validates upstream count and blocker arithmetic rather than trusting summary
flags alone. Upstream-unavailable evidence and local output-capacity insufficiency
remain distinct accepted abstentions. Evaluation is byte deterministic.

## Verification evidence

- focused verifier: `PASS`, 9/9 gates
- native regression: `180/180` tests passed
- installed-package consumer: configured, linked, loaded, and ran successfully
- source/installed ABI v177 header SHA-256:
  `6710B9CA7463E5721060D6A87A71F2DBFCA967E26E676FE3E006576B46216D34`
- machine-readable record:
  `data/round-513-cluster-qualified-persistent-promotion-gate.json`

## Claim boundary

This round proves only a deterministic conjunction over finite, sealed evidence and
declared dependence-cluster policies. It does not prove that the cluster ontology is
complete, that passing units are statistically independent, or that training,
generalization, controller, hardware, safety, or execution claims are justified.

Project completion remains false.
