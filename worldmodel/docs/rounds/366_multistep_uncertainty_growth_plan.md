# Round 366 preregistration: multistep uncertainty growth

## Motivation

ABI v35 certifies adjacent reduced-set transitions. A robot planner needs to understand
how conservative remainder uncertainty accumulates across a complete time partition,
and whether repeated reduction causes useful bounds to become too wide.

## Frozen analysis

Compose the discrete Taylor maps across each ordered partition while tracking two
quantities separately:

1. physical uncertainty propagated from the original residual, derivative, and
   curvature bounds;
2. representation inflation introduced by axis-aligned order reduction.

For each horizon prefix, report the certified physical coordinate radii from the ABI
v34 reduced set. Separately propagate conservative representation-risk radii

$$
E_Q^+=E_Q+wE_J+\Delta_Q,\qquad E_J^+=E_J+\Delta_J,
$$

where $(\Delta_Q,\Delta_J)$ are the discarded radii newly replaced by axis generators
at that prefix. Report the dimensionless upper bound

$$
I=E_Q/q_*+E_J/j_*.
$$

This is deliberately an upper bound on exposure to correlation loss, not exact volume
or marginal-width inflation. The certificate remains physically valid when $I$ exceeds
a finite nonnegative caller threshold, but marks the prefix unusable and withholds
fused publication. Scales are inherited from ABI v34 and cannot be retuned here.

## Preregistered gates

1. zero-reduction multistep composition agrees with direct Taylor propagation;
2. nonzero remainder growth is enclosed at every prefix;
3. physical uncertainty and representation inflation are separated;
4. normalized inflation metric is dimensionally valid and deterministic;
5. threshold abstention is distinct from physical invalidity;
6. hybrid ambiguity remains an atomic abstention;
7. nested ABI v35/partition/frame/unit/provenance binding;
8. ordering, capacity, nonfinite, duplicate, and alias atomic failure;
9. partition permutation and representation invariance within declared limits;
10. rollback, replay, allocation, package, C17, timing, and authority.

## Claim boundary

Passing will establish a bounded multistep uncertainty-growth account for the frozen
partition and reduction scheme. It will not establish tightness, stochastic
calibration, optimal reduction schedules, arbitrary-duration stability, global
trajectory existence, WCET, hardware safety, deployment, or execution authority.
