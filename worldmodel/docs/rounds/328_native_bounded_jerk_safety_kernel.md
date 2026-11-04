# Round 328: native bounded-jerk safety kernel

## Result

Accepted: **PASS, 10/10 preregistered gates**.

The sealed artifact is
`data/round-328-native-bounded-jerk-safety-kernel.json`.

## Native implementation and evidence

The warning-clean C++17 implementation evaluates a fixed-capacity, 32-slice
rotating-ellipsoid certificate without dynamic allocation in the evaluation
region. It consumes the Round 327-selected calibrated angular-jerk bound of
`11,145,000 rad/s^3` directly.

Across six static, translating, rotating, positively and negatively accelerating,
covariance-inflated, and jerk-bounded fixtures, native and Python safe/unsafe
decisions are identical. Maximum errors are:

- quadratic slice margin: `7.105427357601002e-15`;
- reachable angle: `2.220446049250313e-16 rad`;
- reachable inflation: `6.938893903907228e-18 m`;
- global-frame covariance margin: `1.4210854715202004e-14`.

Negative, non-finite, invalid-geometry, and excessive-slice inputs fail closed.
The sealed binary is `312,320 bytes`; measured kernel time is `2,824.05 ns` at
the median and `3,176.912 ns` at the sampled p99. These are empirical workstation
measurements, not worst-case execution-time guarantees.

## Corrected evaluation defect

An initial run passed 9/10 because the exact semantic-replay assertion included
the intentionally variable timing measurement. The verifier was corrected to
exclude only `kernel_ns`; all certificate and decision fields remain under exact
replay. No numerical threshold or physical implementation was changed.

## Claim boundary

This establishes a native reference implementation of the declared finite-
horizon bounded-jerk geometry for the tested fixtures. It does not establish a
multi-obstacle action filter, planner parity, ROS2/DDS integration, hard WCET,
hardware safety, deployment approval, or execution authority.
