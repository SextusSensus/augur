# Round 329: native multi-obstacle action filter

## Result

Accepted: **PASS, 10/10 preregistered gates**.

The sealed artifact is
`data/round-329-native-multi-obstacle-action-filter.json`.

## Native implementation and evidence

The C++17 filter preserves candidate order and composes the hash-pinned Round 328
kernel over every declared action-obstacle pair. Each action is admissible if and
only if all required obstacle certificates are safe. The output records minimum
margin, stable blocking-obstacle identity, per-action pair count, and total pair
count.

Six sealed fixture families cover mixed, all-blocked, duplicate-action, equal-
margin tie, near-boundary, covariance, and bounded-jerk behavior. Native decisions
and witnesses match an independent Python all-pairs composition; maximum margin
error is `1.1102230246251565e-16`. Obstacle permutation leaves decisions and
margins unchanged, and an equal-margin blocking tie selects obstacle ID `3`.

Nine empty, missing, negative, non-finite, duplicate-ID, invalid-geometry, and
capacity-overflow cases return no admissible or partial results. At the declared
maximum of 16 actions, 32 obstacles, and 8 slices, all `512` pairs are evaluated.
Sampled filter time is `1.279708 ms` median and `2.08388447 ms` p99. The binary is
`314,880 bytes`. Timing is empirical workstation evidence, not a WCET bound.

## Corrected fixture defect

An initial complete run passed 9/10 because its intended equal-margin blocking
fixture placed the action `20 mm` from an ellipsoid with a `5 mm` relevant axis.
The implementation correctly classified it safe and returned no blocker. The
fixture was corrected to `2 mm`; no algorithm or acceptance threshold changed.

## Claim boundary

This establishes deterministic fixed-capacity conjunction over declared action-
obstacle proposals. It does not establish a stable external C ABI, planner
optimality, perception quality, ROS2/DDS behavior, hard WCET, hardware safety,
deployment approval, or execution authority.
