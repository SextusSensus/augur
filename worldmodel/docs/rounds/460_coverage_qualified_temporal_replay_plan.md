# Round 460 preregistration: coverage-qualified timestamp-derived temporal replay

## Objective

Join ABI v123 with ABI v110 timestamp-derived temporal replay. Require the replay's
calibration identity, candidate, robust context, target embodiment/action space,
live-state identity, ordered axes/units, and proposed values to match the qualified
proposal. Preserve the verified clock domain, sample time, elapsed duration, slew
limits, and feasible intervals.

## Preregistered gates

1. content-bind and independently validate ABI v123 and ABI v110;
2. accept only the qualified-proposal plus feasible-replay conjunction;
3. propagate coverage, proposal, or temporal abstention as an empty typed abstention;
4. require exact calibration/candidate/context/body/space/live-state/channel/axis/unit/
   proposed-value correspondence;
5. preserve statistical evidence lineage and timestamp-derived feasible intervals;
6. reject stale identities, crossed lineages, time/clock mismatch, malformed intervals,
   nonfinite values, hidden tails, reserved data, and aliases atomically;
7. expose deterministic C17 ABI v124 without claiming current wall-clock freshness,
   IID truth, controller/safety/policy authority, hardware approval, or execution.

## Claim boundary

Passing will establish that the coverage-qualified minimax proposal also passed the
declared timestamp-derived slew-feasibility replay at its recorded sample time. It will
not prove that the sample remains fresh now, that statistical assumptions hold, or that
the proposal is safe or authorized for physical execution.

