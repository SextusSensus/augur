# Round 390: live-state revalidation checkpoint

## Result

**PASS.** ABI v54 requires independently identified live-state evidence to match the
episode and state identity supporting a still-current ABI v53 recommendation.

## Evidence

- exact and nonregressing newer observation IDs pass when episode/state identity matches;
- episode mismatch, state mismatch, observation regression, and sample-time mismatch
  produce explicit abstention with no candidate;
- an expired ABI v53 envelope cannot pass revalidation;
- cross-clock comparison is rejected atomically;
- ABI v53 tampering fails replay atomically;
- revalidation leaves the original proposal certificate byte-identical;
- runtime-active, hardware-approved, and execution-authorized remain false;
- package 0.54 advertises ABI v54; native/C17 suite passes 57/57.

Implementation: `native/worldmodel_live_state_revalidation.cpp`. Verifier:
`experiments/390_live_state_revalidation_harness.py`. Machine receipt:
`data/round-390-live-state-revalidation.json`.

## Meaning

Freshness alone says that a proposal is young enough. Revalidation additionally says
that a separately identified state sample names the same episode and state revision at
the evaluation tick. A mismatch is evidence for abstention, not permission to reinterpret
the old recommendation.

## Claim boundary

Hash equality is identity equality only. ABI v54 does not prove collision resistance,
sensor integrity, estimation accuracy, physical closeness, control stability, hardware
approval, command generation, or execution authorization.

