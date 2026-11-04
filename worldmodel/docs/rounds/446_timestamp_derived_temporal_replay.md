# Round 446 result: timestamp-derived temporal slew replay

## Result

PASS. ABI v110 removes an independently supplied duration from the temporal decision.
It content-binds a previous-command state, ABI v107 calibration, ABI v106 embodiment
mapping, and ABI v104 live-state revalidation, then derives

\[
\Delta t=(t_{live}-t_{previous})s_{tick}.
\]

The mapping receipt explicitly proves that the live source embodiment/action space maps
to the calibrated target embodiment/action space. This closes ABI v109's identity-domain
restriction without pretending that different embodiment identifiers are equal.

## Verified gates

- zero-change, exact boundary, interior, and infeasible per-axis slew cases;
- positive monotonic timestamp difference and finite derived duration;
- exact content identities for all four supplied inputs;
- source-to-target embodiment, action-space, candidate, context, live-state, axis, and
  unit lineage;
- structurally empty upstream abstention without proposal clipping;
- atomic rejection of stale hashes, mixed clocks, nonmonotonic time, invalid clock
  scale, broken mapping lineage, malformed parents, invalid rates, incomplete shapes,
  reserved data, and output aliases;
- deterministic C17 ABI v110, package 1.10.0 metadata, and 113/113 native tests;
- limiter, controller, runtime, hardware, execution, policy, and safety authority remain false.

## Clock-scale limitation

The `seconds_per_tick` scale is now content-bound inside the previous-command state, but
it is still caller-originated. ABI v110 proves faithful arithmetic under that declared
scale; it does not establish physical oscillator calibration or timestamp truth. A next
step should replace the floating scale with an independently identified exact rational
clock-scale receipt.

## Claim boundary

This is timestamp-derived, per-axis first-order feasibility. It does not prove that the
previous command was transmitted or achieved, model acceleration or jerk, establish
tracking/stability, certify hardware, or authorize execution.

Evidence: `data/round-446-timestamp-derived-temporal-replay.json`.

