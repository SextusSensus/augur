# Round 393 preregistration: calibrated axis-transform validation

## Objective

Apply a certified affine calibration transform to each structurally mapped logical axis,
while propagating bounded calibration uncertainty and remaining command-free.

## Mathematical contract

For logical value `x`, scale interval `[s-, s+]`, and offset interval `[b-, b+]`, compute
the outward-rounded channel interval

`Y = [s-, s+] * x + [b-, b+]`.

The transformed proposal is admissible only when the entire interval `Y` lies inside the
channel's closed calibrated limit interval. Partial overlap or disjointness must abstain;
no midpoint-only decision is permitted.

## Gates

1. replay and byte-bind ABI v56;
2. bind calibration set, revision, provenance, embodiment, schema, and channel IDs;
3. outward-round interval multiplication and addition for positive/negative/zero values;
4. require one unique calibration record per mapped channel;
5. reject malformed, nonfinite, reversed, wrong-channel, duplicate, or missing records;
6. accept exact contained boundaries and abstain on any interval escape;
7. calibration storage permutation yields a byte-identical canonical receipt;
8. expose calibrated intervals, never a scalar device command;
9. deterministic, fixed-allocation, C17/package surface and false execution authority;
10. disclose floating-point, calibration-source, drift, and hardware claim boundaries.

## Claim boundary

Passing will prove interval-safe affine transformation under supplied calibration bounds.
It will not prove calibration truth, account for unmodelled nonlinearities or drift,
communicate with hardware, approve a robot, generate a command, or authorize execution.
