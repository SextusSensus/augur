# Round 444 result: robust temporal slew envelope

## Result

PASS. ABI v108 tests whether each calibrated ABI v107 proposal channel is reachable
from a declared previous command over positive duration \(\Delta t\) under maximum
absolute slew rate \(r_i\):

\[
R_i=[u_i^{prev}-r_i\Delta t,\;u_i^{prev}+r_i\Delta t].
\]

It returns both \(R_i\) and its intersection with the calibrated interval:

\[
F_i=R_i\cap[\ell_i,h_i].
\]

The proposal is feasible only when every \(F_i\) is nonempty and contains the original
proposed value. ABI v108 never clips or replaces that value; infeasibility produces an
abstention.

## Verified gates

- zero-change, exact-rate-boundary, interior, and infeasible cases for every action mode;
- exact axis, unit, candidate, calibration, embodiment, action-space, and live-state
  lineage plus explicit reachable/intersection intervals;
- finite positive duration, finite nonnegative rates, finite previous values, complete
  canonical channels, zero tails, and finite arithmetic;
- structurally empty upstream abstention;
- stale identities, clock mismatch, mixed physical identities, malformed parents,
  incomplete channels, invalid units, overflow/nonfinite arithmetic, hidden tails, and
  aliases reject atomically;
- deterministic C17 ABI v108, package 1.8.0 metadata, and 111/111 native tests.

## Clock-lineage limitation

ABI v107 carries the live-state identity but not the ABI v104 clock-domain field.
Consequently ABI v108 proves equality between caller-declared previous and current clock
IDs, but cannot yet prove that the current declaration descends from ABI v104. This is
an explicit unresolved lineage gap, not a hardware-clock claim.

## Claim boundary

This is only a first-order, per-axis slew test. It does not synthesize a limiter, prove
acceleration or jerk feasibility, model coupled actuator dynamics, establish tracking
or stability, approve safety, or authorize command transmission. All limiter,
controller, runtime, hardware, policy, safety, and execution fields remain false.

Evidence: `data/round-444-robust-temporal-slew-envelope.json`.

