# Round 383 preregistration: certified interval materialization

## Objective

Convert semantic affine states into consumer-facing coordinate intervals with deterministic
outward rounding, without altering the underlying exact axes or confusing interval
geometry with semantic identity.

## Method

For coordinate $j$, compute a reproducible nonnegative radius from

$$
r_j=\sum_i|g_{ji}|,
$$

using a declared order-independent accumulation algorithm, then outward-round
$[\bar x_j-r_j,\bar x_j+r_j]$. The receipt binds the source semantic certificate,
algorithm version, dimension, units, and resulting endpoints.

## Gates

1. every endpoint encloses a high-precision independent reference;
2. axis and state permutations produce byte-identical canonical intervals;
3. exact and coarsened semantic statuses remain visible in the interval receipt;
4. interval materialization never claims semantic identity;
5. zero, subnormal, mixed-scale, and cancellation-adjacent fixtures are covered;
6. units, frame, state identity, time, sensor/contact, and provenance bind;
7. nonfinite axes/center, duplicate IDs, dimension, capacity, evidence, certificate, and
   alias failures are atomic;
8. endpoint overflow fails closed;
9. deterministic fixed allocation and C17/package surface;
10. timing disclosure and no hardware/execution authority.

## Claim boundary

Passing establishes deterministic interval materialization from certified affine states.
It does not preserve correlations in the interval output, prove collision safety, or
authorize robot execution.

