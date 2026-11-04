# Round 353: time-aligned resource propagation

## Result

Accepted: **PASS, 10/10 sealed gates**. Canonical evidence is
`data/round-353-time-aligned-resource-propagation.json`.

## Transaction

ABI v23 closes the explicit Round-352 epoch gap by binding the accepted measured
joints at $t_1=t_0+\Delta t$ and measured resource state at $t_0$ to one declared
ABI-v19 propagation at $t_1$. Every prior contact, mode, exposure, thermal, and source
record must be identity- and byte-equal to the accepted reconciliation output; every
horizon dynamics state must likewise equal the accepted measured joint state.

The unchanged ABI-v19 path advances compliant contact, mode persistence, prescribed-
wrench floating dynamics, inverse dynamics, actuator exposure, electrothermal state,
and shared-source state into private scratch. Only full physical feasibility publishes
the complete aligned resource state.

## Temporal evidence

All committed resource timestamps advance from `0.1 s` to `0.2 s`; the maximum
physics residual is approximately $9.20\times10^{-10}$. Exact ABI-v18 contact force,
derived ABI-v19 wrench, and ABI-v15 prescribed-contact certificate bytes agree.

The first subdivision attempt correctly failed because it reused the full-step free
normal velocity for shorter intervals. The equation audit used

$$
J_n=F\Delta t,\qquad v_{free,n}=-W_{nn}J_n=-2(98.1)\Delta t,
$$

for the sealed one-contact equilibrium with $W_{nn}=2$. With this interval-consistent
declared input and unchanged hybrid policy, 1/2/4/8 terminal resource differences are
below $3.1\times10^{-10}$. The unscaled input legitimately changes sustained contact
to impact and remains a negative boundary. Subdivision is an integration diagnostic,
not repeated sensor reconciliation or a general hybrid-convergence claim.

One hundred aligned substeps preserve `0.981 m` normal deformation, `48.11805 J`
stored energy, finite thermal/source state, monotone nonnegative cumulative quantities,
and physical residual below $10^{-7}$.

## Failure, ABI, and authority evidence

Joint/actuator/thermal identity permutations preserve results. Solver exhaustion,
unstable support, actuator, thermal, and source failures commit no state. Stale or
excessive gaps, changed prior bytes, identity/capacity failures, and top-level or deep
nested aliases fail without writing. Thirty-two full replays are byte-identical.
The implementation is fixed-capacity and allocation-free; warning-clean C17 and all
26 native ABI tests pass.

Proposal-only remains true; runtime-active, hardware-approved, and execution-
authorized remain false.

## Claim boundary

This establishes time alignment for one declared ABI-v19 propagation and the sealed
equilibrium/subdivision regime. It does not establish horizon-input sensor truth,
general interpolation accuracy, arbitrary-step or hybrid convergence, event
localization, calibrated integration error, asynchronous fusion, out-of-sequence
correction, continuous-time truth, WCET, hardware safety, deployment, or authority.
The overall project remains incomplete.
