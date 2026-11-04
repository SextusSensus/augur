# Round 447 preregistration: exact clock-scale receipt

## Objective

Replace ABI v110's floating, previous-state-local `seconds_per_tick` declaration with a
separate content-identified clock-scale receipt. Represent seconds per tick exactly as
a positive reduced rational number

\[
s_{tick}=n/d,
\]

and require its clock-domain identity to match both timestamped states. Derive elapsed
seconds using checked arithmetic, with no independently supplied duration.

## Preregistered gates

1. require positive nonzero numerator and denominator in canonical reduced form;
2. content-bind the scale receipt and match its clock domain to previous and live time;
3. reproduce exact tick differences whose rational durations are integral, fractional,
   and near the supported arithmetic boundary;
4. reject zero denominators, unreduced ratios, mixed clocks, overflow, nonmonotonic time,
   stale identities, malformed receipts, reserved data, and aliases atomically;
5. preserve ABI v110 mapping/candidate/context/state lineage and abstention behavior;
6. expose deterministic C17 ABI v111 with no controller, limiter, runtime, hardware,
   safety, policy, or execution authority.

## Claim boundary

Passing will prove exact arithmetic and internal identity consistency under a supplied
clock calibration. It will not prove the calibration's physical truth, oscillator
stability, synchronization to another device, actuator tracking, safety, or execution.
