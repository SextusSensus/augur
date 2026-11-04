# Round 357: bounded moving-frame contact-point kinematics

## Result

Accepted: **PASS, 10/10 sealed gates**. Canonical evidence is
`data/round-357-bounded-moving-frame-contact-point-kinematics.json`.

## Correct operation order

ABI v27 separates coordinate change from physical point motion:

$$
\text{capture}\to\text{ABI-v26 frame enclosure}
\to U+\omega\times r\to\text{ABI-v25 temporal transport}\to\text{ABI-v24 fusion}.
$$

The initial pre-build draft was discarded because it mixed horizon-frame point
corrections into capture-frame components before rotation. The retained implementation
uses the factored pure ABI-v26 enclosure and never double-rotates the correction.

For interval angular velocity $\Omega$, lever arm $L$, and origin velocity $U$, exact
scalar product hulls and interval subtraction enclose each component of
$U+\Omega\times L$. The sign roles are explicit: $r$ points from moving origin to
contact point, and $U$ is moving-origin minus reference-origin velocity.

## Evidence

An independent exhaustive enumeration of all 64 angular-velocity/lever-arm corner
pairs is enclosed. The sealed cross-product hull is approximately
`[-0.0012,0.0012]`, `[0.0079,0.0123]`, and `[-0.0013,0.0013] m/s`. Right-hand-rule,
operand-reversal, and zero-factor controls pass. Omitting the cross product and using
componentwise multiplication both fail the non-axis-aligned negative control.

The exact zero-correction case composes through ABI v26/v25/v24/v23 with maximum
physics residual approximately $9.203\times10^{-10}$. Widening inputs never shrinks
the corrected interval, and a near-threshold correction abstains.

For changing-normal evidence, exhaustive corners verify
$\dot g=n^Tv_p+\dot n^Td$. This branch is certificate-only: it invalidates the cloned
record before fusion and cannot publish until a geometry-aware temporal integrator is
defined. Contract, capacity (`rc=2`), alias (`rc=7`), permutation, covariance,
downstream rollback, 32 byte replays, allocation/package, and all 30 native tests pass.

## Claim boundary

This establishes finite-box point-velocity and gap-rate kinematics under declared
horizon-frame quantities, with same-normal composition only. It does not establish
angular velocity, lever arm, origin velocity, surface normal, displacement, geometry,
or sign-role truth; changing-normal gap integration; correlation-tight bounds;
deformable contact; perception/calibration truth; WCET; hardware safety; deployment;
or execution authority. The overall project remains incomplete.
