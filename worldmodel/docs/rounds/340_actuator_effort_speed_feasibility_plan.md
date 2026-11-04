# Round 340 preregistration: actuator effort-speed feasibility

Round 339 computes required joint effort but does not determine whether a motor,
transmission, or linear actuator can supply it. Add an analytic actuator-envelope
certificate that consumes joint effort and velocity without granting authority.

Each actuator must declare stable actuator/joint identity, revolute or prismatic
effort units, signed joint-to-motor transmission ratio and efficiency convention,
continuous effort limit, peak effort limit with maximum admissible peak duration,
no-load speed, and a piecewise-linear signed effort-speed envelope. Include a
bounded regenerated/backdriven quadrant contract instead of assuming motoring and
braking symmetry. Map joint velocity and effort into actuator coordinates with
explicit power consistency and loss direction.

For an instantaneous state, report continuous, peak, speed, and quadrant
feasibility, normalized margins, limiting actuator/joint and constraint witness,
mechanical input/output power, and declared loss. For a bounded trajectory sample
stream, accumulate peak exposure duration without allocation and fail closed on
time reversal or gaps beyond a declared bound. Compose the result with Round 338
rate/geometry and Round 339 required-effort evidence without execution authority.

The sealed harness must test:

1. direct-drive revolute, geared revolute, and linear actuator cases against
   independent analytic effort/speed/power calculations;
2. continuous pass, continuous fail/peak pass, peak fail, overspeed, motoring,
   braking, regeneration, and prohibited-quadrant outcomes;
3. signed ratio, efficiency, effort, speed, and power transformations with exact
   unit and loss identities in both motion directions;
4. piecewise-linear envelope interpolation at knots, immediately around knots,
   zero speed, no-load speed, and sign reversals with stable limiting witnesses;
5. peak-duration accumulation at, below, and above the declared boundary under
   stream partitioning and bounded timestamp jitter;
6. joint/actuator storage permutation, deterministic ties, identity propagation,
   and no cross-candidate or cross-actuator leakage;
7. zero/invalid ratios or efficiency, malformed/nonmonotone envelopes, duplicate
   IDs, unit mismatch, non-finite values, timestamp reversal/gaps, capacity,
   overflow, and aliasing fail without partial output;
8. fixed-capacity/allocation-free native C ABI integration while ABIs v1-v9 and
   the relocatable SDK remain intact;
9. warning-clean deterministic builds and empirical timing distributions;
10. proposal-only, runtime-inactive, hardware-false, execution-false authority.

Passing may establish actuator-envelope feasibility for declared parameters and
bounded observations. It cannot establish thermal state, battery/bus voltage
sag, current-controller dynamics, gearbox backlash/compliance, parameter truth,
contact stability, closed-loop tracking, WCET, hardware safety, deployment, or
authority.
