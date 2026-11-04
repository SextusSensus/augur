# Round 450 result: actuation tracking residual

## Result

PASS. ABI v114 evaluates complete ABI v113 telemetry channel by channel using

\[
e_i=y_i-u_i,\qquad \rho_i=|e_i|/\tau_i,
\]

where (u_i) is the content-bound command, (y_i) the reported measurement, and
\(\tau_i>0\) a declared tolerance. Zero, exact-boundary, within-tolerance, and
outside-tolerance cases are distinguished without clipping or changing commands.

## Verified gates

- exact signed and normalized residual mathematics;
- outside-tolerance results are accepted evaluations, not malformed-input failures;
- partial telemetry produces a structurally empty abstention;
- exact telemetry/evidence hashes and source, device, session, sequence, candidate,
  embodiment, action-space, clock, axis, and unit lineage;
- atomic rejection of zero, negative, or nonfinite tolerances, incomplete shapes,
  stale identities, mixed lineage, nonfinite/overflowing arithmetic, hidden tails,
  malformed evidence, reserved data, and aliases;
- deterministic C17 ABI v114, package 1.14.0 metadata, and 117/117 native tests.

## Causal boundary

The residual is descriptive under caller-declared tolerances. ABI v114 does not prove
sensor calibration, telemetry authenticity, causal actuator performance, stability, or
safety. It grants no controller, runtime, hardware, execution, policy, or safety authority.

Evidence: `data/round-450-actuation-tracking-residual.json`.

