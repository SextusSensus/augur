# Round 450 preregistration: actuation tracking residual

## Objective

Quantify, without granting control authority, how closely each measured ABI v113
channel tracks its content-bound commanded value. Use caller-declared finite positive
per-channel tolerances and compute

\[
e_i=y_i-u_i,\qquad \rho_i=|e_i|/\tau_i.
\]

Report exact signed residuals, normalized residuals, and whether every channel satisfies
\(|e_i|\le\tau_i\). Incomplete telemetry must abstain rather than manufacture residuals.

## Preregistered gates

1. reproduce zero, exact-tolerance-boundary, within-tolerance, and outside-tolerance cases;
2. content-bind ABI v113 plus the telemetry record containing command and measurement;
3. preserve source, device, session, sequence, candidate, embodiment, action-space,
   clock, axis, and unit lineage;
4. abstain on partial ABI v113 evidence and publish no residual channels;
5. reject zero/negative/nonfinite tolerances, nonfinite or overflowing arithmetic,
   stale identities, mixed telemetry, hidden tails, malformed receipts, and aliases;
6. expose deterministic C17 ABI v114 with no controller, runtime, hardware approval,
   future-command policy, safety, or execution authority.

## Claim boundary

Passing will establish a descriptive per-channel tracking residual under declared
tolerances. It will not establish sensor calibration, producer authenticity, causal
actuator performance, closed-loop stability, safety, or permission to transmit a
subsequent command.
