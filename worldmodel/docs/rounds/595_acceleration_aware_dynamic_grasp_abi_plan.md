# Round 595 plan: acceleration-aware dynamic grasp ABI

Status: preregistered before implementation

## Objective

Extend static polyhedral grasp certification to a declared instantaneous rigid-body
motion demand. ABI v240 must construct the Newton–Euler effective external wrench and
delegate closure/resistance/proposal evaluation to ABI v238.

## Equations and frames

All vectors and the inertia tensor are expressed in the declared world frame at the
object center of mass. For mass (m), gravity (g), demanded COM acceleration (a),
world inertia (I), angular velocity (omega), angular acceleration (alpha), and
other applied wrench ((f_e,\tau_e)), the contacts must balance the d'Alembert load

$$
f_{\mathrm{eff}}=f_e+mg-ma,
\qquad
\tau_{\mathrm{eff}}=\tau_e-I\alpha-\omega\times(I\omega).
$$

Each declared applied-wrench scenario receives the same instantaneous inertial shift
and is passed to the existing capped polyhedral resistance program.

## Acceptance gates

1. C17 layout consumer reports ABI v240.
2. Zero velocity/acceleration reduces exactly to static gravity loading.
3. Linear acceleration changes required contact utilization with correct units/sign.
4. Angular acceleration and non-spherical-inertia gyroscopic terms are explicit.
5. Moderate motion remains stable while excessive linear/angular demand fails.
6. Common rigid rotation and deterministic replay preserve scientific quantities.
7. Mass, symmetric-positive-definite inertia, frame identity, finite kinematics,
   nested request identity, reserved fields, and aliasing fail atomically.
8. Output exposes effective wrenches and the complete nested ABI v238 certificate.
9. Strict native tests, predecessor chain, installed C consumer, and public-header
   parity pass.
10. This is instantaneous rigid-body loading, not trajectory-wide dynamic stability,
    compliance, slip evolution, collision freedom, control, safety, or hardware
    execution authority.
