# Round 622 floating-base articulated contact dynamics: sealed progress

Status: sealed on 2026-08-17  
ABI: v269  
Package version: 2.28.0

This record closes every gate in the preregistered Round 622 plan for the bounded
claim below.

## Verified implementation slices

- The exported C ABI declares a coupled `6+n` generalized state, floating-base
  state/action input, articulated input, generalized mass and bias receipts, base,
  joint, link and contact transitions, momentum/work receipts, uncertainty, lineage,
  and permanently false execution-authority fields.
- A zero-joint, zero-contact rigid-base fixture reconstructs the world-frame inertia,
  gyroscopic bias, external wrench and gravity response; semi-implicit translation
  and quaternion rotation match the independent analytical fixture.
- A one-link prismatic fixture reconstructs a symmetric 7x7 mass matrix. For a 2 kg
  base and 1 kg link, its x-translation block is `[[3, 1], [1, 1]]`. A 1 N internal
  joint force over 0.1 s therefore produces base velocity -0.05 m/s and relative
  joint velocity 0.15 m/s, with zero total linear-momentum residual.
- A floating one-revolute fixture now follows the general composite-tree path rather
  than the prismatic specialization. It reconstructs a nonzero base-joint rotational
  inertia cross term, advances the coupled transition, and closes momentum and work.
- A general composite Jacobian construction now augments every link with six base
  columns and sums kinetic-energy contributions across a tree. An independent
  two-prismatic-link fixture reconstructs base mass 4, base-joint terms 2 and 1,
  and joint block `[[2, 1], [1, 1]]`. Applying an internal force to joint one gives
  base/joint velocities `[-0.05, 0.15, -0.10]` m/s after 0.1 s while the six base
  generalized momenta remain zero and work-energy closes.
- The general tree derives gravity generalized force from each link's center-of-mass
  Jacobian and accepts an external base wrench in the same solve. A 4 kg analytical
  fixture produces -9.81 m/s^2 free fall and a 0.7 N m torque produces 1 rad/s^2,
  while relative joint velocities remain zero. Gravity and external work are emitted
  separately and close the energy balance.
- After integration, forward kinematics is rerun from the predicted base pose and
  child joint coordinates. The two-link fixture emits the independently expected
  intermediate-link displacement of 0.01 m while its terminal link remains fixed by
  total-momentum balance.
- The one-link discrete actuator, external, gravity and contact work terms close the
  kinetic-energy balance within the declared tolerance.
- A unilateral link support computes its Jacobian in all seven coordinates and
  applies one impulse to the same coupled solve. The fixture changes both base and
  joint velocities, remains nonpenetrating, and closes momentum including support
  impulse and work.
- The general two-link path now derives support Jacobians across all eight
  coordinates and performs a canonical contact-ID projected solve. Removing the
  support changes both the base and end-joint futures. A two-support fixture remains
  nonpenetrating, conserves momentum including both external impulses, closes
  contact work, and is invariant to input contact storage order. Tangential impulse
  is still zero, so this proves normal multicontact and the declared Coulomb bound,
  not a nonzero-friction stick/slip response.
- The contact receipt now includes a deterministic tangent frame, pre/post slip,
  two tangential impulse components, friction coefficient and cone residual. A
  dedicated sliding fixture produces nonzero tangential impulse, reduces slip, and
  satisfies `||lambda_t|| <= mu lambda_n` while momentum and contact work close.
- Nonzero-velocity bias is reconstructed from centered derivatives of the full mass
  matrix with respect to floating-base orientation tangents and joint coordinates,
  followed by the Christoffel contraction. A two-revolute-link fixture with nonzero
  base angular velocity and joint rates produces nonzero coupled bias; its dedicated
  velocity-bias work receipt closes the discrete kinetic-energy balance.
- Halving the nonzero-velocity step reduces its finite-step spatial-momentum residual
  by more than the preregistered first-order threshold. For the constant-acceleration
  prismatic fixture, two half steps reduce position error relative to the analytical
  solution while preserving the exact terminal velocity.
- Link-array storage permutation preserves the reconstructed physical mass matrix
  and joint transition. Oversized contact uncertainty abstains explicitly, and a
  malformed negative-inertia tree returns unresolved without authorizing execution.
- Reversing a prismatic joint axis together with its coordinate/action sign preserves
  the physical base and link transition. A 90-degree proper rigid-frame rotation
  rotates the base response accordingly, and adding an inactive contact leaves the
  physical future unchanged.
- Package 2.28.0 installs ABI v269 and a separate C17 consumer finds, compiles,
  links and runs against the relocatable package under warnings-as-errors. All 268
  installed public headers are byte-identical to source; nine internal headers remain
  uninstalled. Metadata reports ABI 269. The current ABI header SHA-256 is
  `1EE321B61F091A0C1FB6B8C4D2740248285F087C4FB800544DB0DF4E5975A2B1`.
- Locking the floating base invokes ABI v268 and embeds a byte-identical certificate
  to an independent direct ABI v268 evaluation.
- Replay, time translation, quaternion-sign invariance, request tamper rejection and
  atomic alias failure pass for the currently supported domain.
- The strict warning-as-error full build passes. All three registered ABI v269 tests
  pass: C layout, integration, and invariance. The complete registered suite passes
  381/381 in 804.71 seconds after the final single-revolute routing change.

## Seal audit

- Gates 1-4: exact locked ABI v268 reduction, analytical free base, floating one-link
  mass coupling, and supported two-link coupled response pass.
- Gates 5-7: canonical multicontact with nonzero Coulomb response, work/momentum
  receipts, link transitions, refinement, replay, time, frame, quaternion, axis,
  contact-order, link-order, inactive-contact, and uncertainty monotonicity pass.
- Gate 8: malformed inertia/topology, duplicate contacts, inconsistent locked input,
  overflow, tampering, and aliases fail atomically or emit explicit unresolved
  abstention. Bounded iterative contact solves contain explicit iteration caps and
  fail to `solver_unresolved` when convergence is not established.
- Gate 9: the embedded ABI v268 reduction, strict full build, installed relocatable C17
  consumer, metadata/header parity, and complete 381-test regression pass.

Score change: scientific direction 96% -> 97% (+0.05), robot physics 95% -> 98%
(+0.36), multi-object/contact/agent dynamics 99% -> 100% (+0.10), embodiment
adapters 68% -> 78% (+0.50), and product onboarding 98% -> 99% (+0.02). Overall
moves from 85.54% to **86.57%** (public shorthand 87%). Actual training remains 2%;
production perception, maintained simulator/hardware adapters, independent runtime
safety, real-robot validation, and deployment support remain open.

This establishes bounded tree-structured floating-base rigid dynamics with contact.
It does not establish closed loops, deformables, learned parameters, calibrated
probability, arbitrary robot families, long-horizon stability, real-time control,
hardware validation, safety certification, controller authority, or execution.
