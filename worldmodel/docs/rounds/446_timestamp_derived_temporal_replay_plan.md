# Round 446 preregistration: timestamp-derived temporal slew replay

## Objective

Eliminate ABI v109's caller-declared absolute-time boundary. Recompute the temporal slew
receipt from a content-bound ABI v107 calibration, an ABI v104 live-state receipt, and a
content-bound previous-command state carrying a clock domain and absolute sample time.
Derive

\[
\Delta t = t_{live} - t_{previous}
\]

inside the native function, then evaluate the same per-axis reachable interval used by
ABI v108. The caller must not be able to supply `duration_seconds` independently.

## Preregistered gates

1. derive positive duration exactly from matching-domain monotonic timestamps;
2. reproduce zero-change, boundary, interior, and infeasible slew cases;
3. content-bind calibration, live revalidation, and previous-command state;
4. require candidate, context, embodiment, action-space, and live-state lineage through
   the supplied receipts, with explicit handling of any embodiment mapping transition;
5. abstain on upstream abstention or physical infeasibility without clipping;
6. atomically reject mixed clocks, nonmonotonic time, stale identities, malformed
   parents, nonfinite arithmetic, hidden tails, and aliases;
7. expose deterministic C17 ABI v110 with no controller, limiter, runtime, hardware,
   safety, policy, or execution authority.

## Claim boundary

Passing will prove that the tested duration is derived from two supplied timestamps in
one declared clock domain. It will not prove physical synchronization, timestamp truth,
actuator tracking, closed-loop stability, safety, or permission to transmit commands.
