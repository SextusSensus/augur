# Round 388: exact recommendation receipt

## Result

**PASS.** ABI v52 converts the first ABI v51 exact-semantic ranking entry into a
proposal-only recommendation receipt. It abstains when no exact candidate exists,
including when geometric-only candidates are available.

## Evidence

- exact ranking `[60, 50]` recommends candidate `60` at cost `1.0`;
- geometric-only admissibility returns `ABSTAINED`, with candidate ID zero;
- an entirely empty admissible set also returns `ABSTAINED`;
- cost, unit, objective, action-space, provenance, and evidence bindings survive replay;
- score-storage permutation produces the same recommendation certificate;
- ranking-certificate and recommendation-evidence tampering fail atomically;
- runtime-active, hardware-approved, and execution-authorized remain false;
- generated package metadata identifies ABI v52 and package 0.52;
- native/C17 suite: 55/55.

Implementation: `native/worldmodel_exact_recommendation.cpp`. Verifier:
`experiments/388_exact_recommendation_harness.py`. Machine receipt:
`data/round-388-exact-recommendation.json`.

## Meaning

The reasoning stack can now make a deterministic recommendation from exact physical
evidence without quietly treating a weaker geometric enclosure as equivalent. This is a
decision proposal, not an embodied action: the distinction is represented in the ABI,
not left to prose or caller convention.

## Claim boundary

ABI v52 does not establish observation freshness, bind a control episode, approve a
robot, produce an actuator command, or authorize execution. Its recommendation becomes
stale unless a later layer proves that its state and evidence still apply.

