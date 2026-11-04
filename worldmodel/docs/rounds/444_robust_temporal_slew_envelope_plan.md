# Round 444 preregistration: robust temporal slew envelope

## Objective

Test whether an ABI v107 calibrated proposal is reachable from a content-bound previous
command state over a caller-declared positive time interval. For each axis with maximum
absolute slew rate \(r_i\), the reachable interval is

\[
[u_i^{prev}-r_i\Delta t,\;u_i^{prev}+r_i\Delta t].
\]

Intersect this interval with ABI v107's calibrated bounds and require the proposed value
to lie in the intersection. This is a feasibility receipt, not a command limiter or
controller.

## Preregistered gates

1. reproduce zero-change, exact-rate-boundary, interior, and rate-infeasible cases for
   every action mode;
2. preserve exact axis/unit/candidate/state lineage and expose each reachable interval;
3. require complete canonical axes, matching previous-state identities and units,
   positive finite duration, finite nonnegative rate limits, finite previous commands,
   nonempty intersections, and zero tails;
4. abstain on rate infeasibility or upstream abstention without clipping the proposal;
5. reject stale identities, mixed clocks/embodiments/action spaces, nonfinite arithmetic,
   malformed parents, hidden data, and aliases atomically;
6. expose deterministic C17 ABI v108 with no controller, limiter, runtime, hardware,
   safety, policy, or execution authority.

## Claim boundary

Passing will establish a first-order per-channel slew feasibility test under declared
limits. It will not establish acceleration/jerk feasibility, coupled dynamics, actuator
tracking, stability, safety, or permission to transmit commands.
