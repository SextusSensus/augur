# Round 332: articulated-body action grouping

## Result

Accepted: **PASS, 10/10 preregistered gates**.

The sealed artifact is `data/round-332-articulated-body-action-grouping.json`.

## Physical and native result

One candidate action can now own multiple swept robot-body segments. Its decision
is `safe(a) = AND_b AND_o certificate(a,b,o)`. ABI-v2 results preserve candidate
order and report stable blocking body and obstacle IDs, minimum margin, body
count, and full evaluated-pair count. Permutations preserve results; exact ties
resolve by body ID then obstacle ID. Identical geometry in distinct candidates
remains isolated, and link-specific radii affect only their owning candidate.

Six independent Python/native fixture families cover one- and multi-body actions,
mixed and blocked actions, near-boundary geometry, radius changes, and rotating
bounded-jerk obstacles. Maximum margin error is `1.1102230246251565e-16`. Eight
invalid grouping, duplicate, non-finite, capacity, null, and alias vectors fail
without partial output.

ABI v1 remains version `1`; grouped records use articulated ABI version `2`.
The v2 action/body/result/summary structures are `24 / 72 / 56 / 48 bytes` on x64.
At 16 candidates, four bodies each, and 32 obstacles, all `2,048` pairs are
evaluated in `7.889 ms` sampled median and `20.822 ms` p99. This is empirical
timing, not WCET evidence.

## Claim boundary

This establishes grouped straight swept-segment proposal filtering. It does not
establish forward kinematics, conservative curved motion, self-collision,
perception, ROS2/DDS, hard WCET, hardware safety, deployment, or authority.
