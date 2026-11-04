# Round 542 live joint-effort demand binding: sealed evidence

Round 542 is sealed.

ABI v205 joins every dimensionally explicit torque or force proposal to the current
velocity interval of the same physical robot joint. Torque requires radians per
second; linear force requires metres per second. Effort comes from the exact canonical
provider proposal, while velocity comes independently from the exact current ABI v196
snapshot. The effort adapter transform is never misapplied to velocity.

The mixed revolute/prismatic fixture uses a nontrivial action permutation and reversed
snapshot order. Its canonical `+3 N m` proposal maps to a body value of `-30`, yet the
published demand remains canonical `+3 N m` and binds the same joint's
`[1.25, 2.0] rad/s` interval. Missing, duplicate, or wrong-unit velocities, relabeling,
numeric collisions, malformed intervals, trailing data, substitution, and aliasing
are covered. Virtual targets abstain explicitly.

Complete suites pass 227/227 on Windows and 228/228 on Ubuntu 24.04 Linux. Independent
installed consumers report ABI v205; all 204 installed public headers match source on
both platforms. This binding proves no inverse dynamics, actuator feasibility,
transmission or calibration correctness, collision safety, controller authority,
hardware approval, deployment readiness, or execution authority.
