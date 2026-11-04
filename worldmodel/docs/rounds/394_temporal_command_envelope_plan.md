# Round 394 preregistration: temporal channel-envelope validation

## Objective

Lift ABI v57 calibrated value intervals into a finite-duration, hardware-neutral channel
envelope with bounded rate and acceleration, without producing an executable command.

## Mathematical contract

For each channel, bind an initial measured interval `X0`, proposed target interval `X1`,
duration `T > 0`, rate limit `V`, and acceleration limit `A`. Validate a declared
piecewise-linear transition conservatively using interval displacement and duration:

`|X1 - X0| / T <= V`.

Acceleration validation must include the supplied initial-rate interval and terminal-rate
requirement; no zero-velocity assumption may be implicit. Division and absolute-value
bounds must be outward-rounded.

## Gates

1. replay and byte-bind ABI v57;
2. bind trajectory envelope, clock domain, duration unit, state sample, and provenance;
3. require one unique initial interval and rate/acceleration limit per channel;
4. validate displacement/rate bounds with outward rounding;
5. incorporate bounded initial rate into acceleration feasibility;
6. reject zero/nonfinite duration, malformed intervals, missing/duplicate channels, and
   mismatched units or clocks atomically;
7. accept exact conservative boundaries and abstain on any possible limit violation;
8. expose interval trajectories, not driver messages or actuator writes;
9. deterministic, fixed-allocation, C17/package surface and false execution authority;
10. disclose interpolation, discretization, dynamics, and hardware claim boundaries.

## Claim boundary

Passing will establish kinematic rate/acceleration compatibility for a declared interval
envelope. It will not establish dynamic feasibility, tracking accuracy, controller
stability, collision avoidance, device timing, hardware approval, or execution authority.
