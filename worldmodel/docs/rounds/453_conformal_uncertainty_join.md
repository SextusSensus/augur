# Round 453 result: conformal uncertainty join

## Result

PASS. ABI v117 requires exactly one ABI v116 receipt for every ordered ABI v115 axis,
matches a common dataset/split/sensor context, reconstructs the symmetric interval

\[
[e_i-q_i,\;e_i+q_i],
\]

and recomputes robust-within, ambiguous, or robust-outside status. A missing or extra
axis rejects. An unsupported bound rank causes an aggregate abstention.

## Verified gates

- robust-within, exact-boundary, ambiguous, and robust-outside interval cases;
- one content-bound calibration receipt per ordered axis with no omissions or extras;
- common dataset, split, sensor, source, embodiment, and action-space context;
- complete telemetry/residual/device/session/sequence/candidate/clock/axis/unit lineage;
- ABI v115 or any required ABI v116 abstention propagates to an empty evaluated result;
- stale hashes, mismatched or duplicate axes, unit/context mismatches, malformed bounds,
  hidden identities, reserved data, and aliases reject atomically;
- deterministic C17 ABI v117, package 1.17.0 metadata, and 120/120 native tests.

## Statistical boundary

ABI v117 proves complete use of the supplied conformal bounds. It does not prove
exchangeability, honest splits, calibration-data truth, universal coverage, or physical
sensor validity. All controller, runtime, hardware, execution, policy, and safety
authority remains false.

Evidence: `data/round-453-conformal-uncertainty-join.json`.

