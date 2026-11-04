# Round 445 result: verified clock-lineage join

## Result

PASS. ABI v109 content-binds an ABI v108 temporal slew receipt and an ABI v104
live-state revalidation receipt, then requires exact equality of candidate, context,
embodiment, action-space, live-state, and clock-domain identities. A feasible slew plus
a revalidated live state produces a verified proposal-only receipt. Either upstream
abstention remains an abstention.

## Verified gates

- exact full-content identities for both supplied receipts;
- exact candidate, context, embodiment, action-space, live-state, and clock-domain joins;
- atomic rejection of every cross-receipt mismatch, stale hash, malformed status,
  zero required identifier, reserved data, and overlapping output;
- deterministic ABI v109 output and strict C17 layout consumer;
- package 1.9.0 metadata and 112/112 native tests;
- limiter, controller, runtime, hardware, execution, policy, and safety authority remain false.

The focused fixture deliberately uses an identity-domain ABI v106 mapping. A mapping to
a different target embodiment or action space cannot satisfy ABI v109's exact-equality
predicate; proving that transformation requires explicit mapping-receipt lineage rather
than treating unequal identifiers as equal.

## Absolute-time limitation

The clock-domain equality is directly checked between ABI v108 and ABI v104. Absolute
sample time is different: ABI v108 stores only a duration and no absolute timestamp.
ABI v109 therefore checks a caller-declared slew sample time against ABI v104's live
sample time. This does **not** prove that the earlier slew computation historically used
that absolute time. The next round will remove that ambiguity by deriving duration from
timestamped inputs during the temporal computation itself.

## Claim boundary

This proves internal consistency of supplied in-memory receipts, not authenticity,
physical clock synchronization, sensor truth, cross-embodiment mapping lineage,
actuator dynamics, controller safety, or execution permission.

Evidence: `data/round-445-verified-clock-lineage-join.json`.

