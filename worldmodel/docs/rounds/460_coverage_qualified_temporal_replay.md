# Round 460 result: coverage-qualified timestamp-derived temporal replay

## Result

PASS. ABI v124 joins ABI v123 with ABI v110 and accepts only the conjunction of a
coverage-qualified calibrated proposal and a feasible timestamp-derived slew replay.
The replay must reference the exact ABI v107 calibration already content-bound by the
qualified proposal.

## Verified gates

- qualified-coverage plus feasible-replay conjunction;
- coverage, proposal, or temporal failure produces a value-empty typed abstention;
- calibration identity, candidate, robust context, embodiment, action space, live-state,
  ordered axes/units, and proposed values match exactly;
- clock domain, previous/live timestamps, elapsed ticks, scale, duration, slew rates,
  and feasible intervals remain intact;
- duration is independently recomputed as elapsed ticks times seconds per tick;
- statistical dataset/partition/assumption/threshold/limiting-axis lineage is preserved;
- stale or crossed identities, time/clock mismatches, malformed values/intervals,
  hidden tails, reserved data, and aliases reject atomically;
- deterministic C17 ABI v124, package 1.24.0 metadata, and 127/127 native tests.

## Claim boundary

ABI v124 establishes coverage qualification and timestamp-derived slew feasibility at
the replay's recorded sample time. It does not establish present-time freshness, prove
the clock's physical calibration or the statistical IID premise, certify safety or
hardware, authorize a controller/policy, activate a runtime, or permit execution.

Evidence: `data/round-460-coverage-qualified-temporal-replay.json`.

