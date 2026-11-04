# Round 409: canonical freshness-bound recommendation layer

## Result

**PASS.** ABI v73 canonicalizes ABI v53 freshness-bound recommendation while replacing
its embedded native ABI v52 recommendation with a typed reference to canonical ABI v72.

## Representation

The fixed 168-byte `WMFR` schema-1 record stores status, identity and temporal evidence,
checked age, selected identities, and child tuple

`(kind=3 exact_recommendation, logical_abi=52, canonical_abi=72, child_digest)`.

Current status requires an exactly recommending child and evaluation in the closed
interval `[observation_time, observation_time + validity_horizon]`. Age is the checked
difference when evaluation is nondecreasing and canonical zero otherwise. Abstention is
required when the child abstains or evaluation lies outside that interval. Overflow of
the interval endpoint is rejected.

## Evidence

- lower and upper boundaries, future evaluation, stale evaluation, and child abstention
  resolve to their native ABI v53 receipts byte for byte;
- the ABI v72 child digest and all shared objective/action/provenance identities bind;
- malformed framing, overflow, noncanonical age, wrong child, and insufficient capacity
  fail atomically;
- the 168-byte parent plus ABI v72/v71/v70 descendants form a 516-byte canonical graph;
- package 0.73 advertises ABI v73; the native and C17 suite passes 76/76.

Implementation: `native/worldmodel_canonical_fresh_recommendation.cpp`. Verifier:
`experiments/409_canonical_fresh_recommendation_harness.py`. Machine receipt:
`data/round-409-canonical-fresh-recommendation.json`.

## Claim boundary

Portable canonical composition now reaches logical ABI v53. ABI v54 through v66 remain
native-layout-dependent. Ticks have meaning only within their bound clock domain, and the
digest is non-cryptographic. This proposal-only evidence does not perceive the environment,
approve hardware, deliver commands, or authorize execution.

