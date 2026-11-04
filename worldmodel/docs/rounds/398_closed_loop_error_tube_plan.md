# Round 398 preregistration: closed-loop tracking-error tube

## Objective

Bound the state-tracking error produced when a certified controller follows the ABI v58
temporal envelope under declared model mismatch and disturbance, then require the entire
error-inflated state tube to remain inside physical and actuator constraints.

## Mathematical contract

For discrete error dynamics

`e_(k+1) = A_cl e_k + w_k`,

propagate an interval/affine error set from bounded initial error `E0` and disturbance set
`W`. A supplied contraction certificate must be independently checked using a declared
induced norm bound `||A_cl|| <= rho < 1`. The finite-horizon tube is

`E_k subseteq A_cl^k E0 (+) sum_(j=0)^(k-1) A_cl^j W`.

No stability claim may rest on an unchecked boolean flag.

## Gates

1. replay and byte-bind ABI v61;
2. bind controller/model revision, sample, horizon, timestep, state axes, units, and
   provenance;
3. independently validate a finite induced-norm contraction bound `rho < 1`;
4. propagate initial-error and disturbance sets with outward rounding for every step;
5. inflate position/rate/force envelopes by the derived tracking-error tube;
6. require complete containment at every finite-horizon step;
7. abstain on any possible constraint escape or noncontractive controller;
8. reject malformed, nonfinite, missing, duplicate, stale, or identity-mismatched
   controller evidence atomically;
9. deterministic, fixed-allocation, C17/package surface and false execution authority;
10. disclose linearization, norm conservatism, discretization, saturation, and hardware
    boundaries.

## Claim boundary

Passing will establish a finite-horizon tracking-error enclosure under supplied linear
closed-loop and disturbance bounds. It will not prove global nonlinear stability,
controller implementation fidelity, saturation recovery, unmodelled contact behavior,
hardware approval, command delivery, or execution authorization.
