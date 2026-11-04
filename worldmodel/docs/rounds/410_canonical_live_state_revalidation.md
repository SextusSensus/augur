# Round 410: canonical live-state revalidation layer

## Result

**PASS.** ABI v74 canonicalizes ABI v54 live-state revalidation while replacing its
embedded native ABI v53 freshness receipt with a typed reference to canonical ABI v73.

## Representation

The fixed 160-byte `WMLR` schema-1 record stores revalidation status, sample and state
identity evidence, four derived match predicates, selected identities, and child tuple

`(kind=4 fresh_recommendation, logical_abi=53, canonical_abi=73, child_digest)`.

The resolver recomputes episode equality, state equality, nondecreasing observation ID,
and sample/evaluation-time equality from the child. Revalidation additionally requires a
current child and equal clock domain. Every permitted failure abstains with candidate zero.

## Evidence

- exact-state, newer-observation, episode mismatch, state mismatch, older observation,
  time mismatch, and stale-child receipts resolve byte for byte;
- false serialized match claims are rejected against independently supplied child evidence;
- malformed framing, wrong child, and insufficient capacity fail atomically;
- the parent plus ABI v73/v72/v71/v70 descendants form a 676-byte canonical graph;
- package 0.74 advertises ABI v74; the native and C17 suite passes 77/77.

Implementation: `native/worldmodel_canonical_live_state_revalidation.cpp`. Verifier:
`experiments/410_canonical_live_state_revalidation_harness.py`. Machine receipt:
`data/round-410-canonical-live-state-revalidation.json`.

## Claim boundary

Portable canonical composition now reaches logical ABI v54. ABI v55 through v66 remain
native-layout-dependent. This validates supplied identity evidence; it does not perform
perception, state estimation, sensor synchronization, hardware approval, command delivery,
or execution authorization.

