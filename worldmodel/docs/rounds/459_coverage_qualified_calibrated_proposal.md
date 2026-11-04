# Round 459 result: coverage-qualified calibrated robust proposal

## Result

PASS. ABI v123 joins an ABI v122 evidence context with an ABI v107 calibrated robust
proposal. A proposal is qualified only when the evidence is sufficient and embodiment,
action space, channel count, ordered target axes, and target units agree exactly.

The qualified payload preserves the candidate chosen by the ambiguity-aware robust
finite-frontier path—the project's finite minimax decision chain—together with its
robust context and live-state identity.

## Verified gates

- sufficient evidence plus an exact physical-channel match qualifies the proposal;
- evidence-insufficient, evidence-unavailable, and proposal-unavailable cases produce
  distinct typed abstentions with zero channels and no action values;
- candidate, robust context, calibration, live-state identity, values, and bounds remain
  unchanged in a qualified receipt;
- dataset/split/audit partition, sensor, assumption, failure probability, threshold,
  limiting axis, lower bound, and evidence margin remain traceable;
- stale identities, crossed body/action spaces, axis count/order/unit differences,
  malformed values/bounds, hidden tails, reserved data, and aliases reject atomically;
- live-state freshness, IID truth, and all controller/runtime/hardware/execution/policy/
  safety authority remain false;
- deterministic C17 ABI v123, package 1.23.0 metadata, and 126/126 native tests.

## Claim boundary

ABI v123 establishes that a calibrated minimax-derived proposal and sufficient
conditional coverage evidence refer to identical declared physical channels. It does
not establish current temporal freshness, validate IID assumptions, certify safety or
hardware, activate a runtime, approve a policy, or authorize execution.

Evidence: `data/round-459-coverage-qualified-calibrated-proposal.json`.

