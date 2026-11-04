# Round 447 result: exact clock-scale receipt

## Result

PASS. ABI v111 content-binds an ABI v110 temporal replay to a separate clock-scale
receipt whose seconds-per-tick value is the canonical reduced rational number (n/d).
It verifies clock identity and floating replay consistency, then publishes elapsed time
as an exact reduced fraction:

\[
\Delta t=\frac{(t_{live}-t_{previous})n}{d}.
\]

Common factors are cancelled before multiplication, and overflow is rejected before it
can corrupt the receipt.

## Verified gates

- integral, fractional, and maximum-supported exact rational durations;
- positive numerator and denominator with `gcd(n,d)=1`;
- exact scale and replay content identities plus clock-domain equality;
- preservation of ABI v110 feasibility/abstention and mapping, candidate, context,
  embodiment, action-space, and live-state lineage;
- atomic rejection of zero or unreduced ratios, stale identities, mixed clocks,
  inconsistent durations, malformed replay state, arithmetic overflow, reserved data,
  and aliases;
- deterministic C17 ABI v111, package 1.11.0 metadata, and 114/114 native tests;
- limiter, controller, runtime, hardware, execution, policy, and safety authority remain false.

## Calibration-truth limitation

The scale is exact and separately identified, but its physical calibration remains an
external fact. ABI v111 proves arithmetic and lineage consistency, not oscillator truth,
stability, synchronization, or traceability to a metrology standard.

## Claim boundary

ABI v111 audits the supplied temporal replay. It does not prove that the previous
command was issued or achieved, establish actuator tracking, certify closed-loop safety,
or authorize execution.

Evidence: `data/round-447-exact-clock-scale-receipt.json`.

