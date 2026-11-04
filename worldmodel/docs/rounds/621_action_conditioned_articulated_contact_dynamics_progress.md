# Round 621 action-conditioned articulated contact dynamics: sealed progress

Status: sealed on 2026-08-17  
ABI: v268  
Package version: 2.27.0

ABI v268 treats robot links as one fixed-base articulated mechanism rather than
independent bodies. It reconstructs Newton-Euler bias and every generalized
mass-matrix column, derives link contact Jacobians through forward kinematics,
combines actuator effort and unilateral contact in generalized coordinates, advances
joint/link state, and emits limit, effort, work/energy, uncertainty, lineage, and
authority receipts. The pre-seal scope amendment explains why floating-base dynamics
require a separate coupled 6+n gate and receive no credit here.

## Verification

- Strict MSVC warning-as-error full build passes; all registered tests pass 378/378
  in 812.01 seconds.
- Focused ABI v268 layout/integration/invariance passes 3/3; its embedded predecessor
  run also exercises the ABI v267/ABI v266 sustained-contact chain.
- Zero joint count reduces exactly to ABI v267, including a byte-identical nested
  sustained-contact certificate.
- The independent one-link pendulum fixture reconstructs generalized inertia
  0.35 kg m^2, gravity bias 4.905 N m, and acceleration
  (1 - 4.905)/0.35 = -11.157142857 rad/s^2.
- A two-link tree produces a symmetric positive-definite coupled mass matrix with
  nonzero cross term 0.840033289; body, state, and joint storage permutations
  preserve the reconstructed physical matrix.
- A unilateral end-link contact applies 0.03905 N s generalized impulse and arrests
  the gravity-driven negative-velocity branch without penetration.
- Position/velocity and asymmetric effort limits are checked on the predicted state;
  violations never authorize execution.
- Actuator, bias/gravity, and contact work are separate and close the discrete
  kinetic-energy balance in the analytical free/contact fixtures.
- Replay, time translation, joint-axis sign convention, ordering, uncertainty
  monotonicity, tamper refusal, and atomic alias failure pass.
- Installed exported-symbol C consumer builds with warnings as errors and runs from
  the relocatable package; all 267 installed public headers match source and nine
  source headers remain internal.
- ABI v268 header SHA-256:
  `74333E1A6F6D915375F925D5C67D509A6EB135A69BDD01BBF729C72145ED9CAF`.
- Metadata reports package 2.27.0 and articulated contact ABI v268.

Score change: scientific direction 95% -> 96% (+0.05), robot physics 93% -> 95%
(+0.24), multi-object/contact/agent dynamics 98% -> 99% (+0.10), embodiment
adapters 58% -> 68% (+0.50), and product onboarding 97% -> 98% (+0.02). Overall
moves from 84.63% to **85.54%** (public shorthand 86%). Actual training remains 2%;
floating-base dynamics, production, safety, hardware, and deployment remain open.

This establishes bounded fixed-base articulated transition—not floating-base 6+n
dynamics, closed loops, deformables, learned parameters, calibrated probability,
long-horizon stability, real-time control, hardware validation, safety certification,
controller authority, or execution.
