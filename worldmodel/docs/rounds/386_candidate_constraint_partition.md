# Round 386: candidate constraint partition

## Result

**PASS.** ABI v50 partitions finite candidate action IDs by their conjunction evidence
without selecting, ranking, commanding, or executing a candidate.

## Verified partitions

The frozen behavioral fixture produces:

- exact-semantic admissible: `[50]`;
- geometric-only admissible: `[10]`;
- definitely rejected: `[40]`;
- unresolved: `[20, 30]`.

Every candidate appears exactly once. Indeterminate and missing-evidence candidates never
enter either admissible set; definite violations never enter unresolved. Candidate storage
permutation produces byte-identical sorted partitions. Duplicate IDs, mixed action spaces,
mixed provenance, and invalid conjunction certificates fail atomically.

Implementation: `native/worldmodel_candidate_partition.cpp`. Verifier:
`experiments/386_candidate_partition_harness.py`. Receipt:
`data/round-386-candidate-partition.json`. Native/C17 suite: 53/53.

## Meaning

Physical reasoning now supplies a conservative feasible-set partition. It still does not
express task preference. Keeping feasibility separate from preference prevents an
objective function from trading away a proved physical violation or silently accepting
missing evidence.

## Claim boundary

ABI v50 does not rank, select, command hardware, prove liveness, or guarantee task
success. All runtime, hardware, and execution authority remains false.

