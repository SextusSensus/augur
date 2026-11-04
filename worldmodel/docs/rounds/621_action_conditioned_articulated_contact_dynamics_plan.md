# Round 621 plan: action-conditioned articulated contact dynamics

Status: sealed on 2026-08-17; preregistered before implementation; fixed-base scope clarified by
`621a_fixed_base_scope_amendment.md` before sealing  
Target ABI: v268

## Objective

Generalize the physical transition from independent rigid bodies to one bounded
articulated mechanism whose joint constraints, actuator commands, gravity, and
environment contacts are solved together. This is the next robotics-specific bridge:
an arm, gripper, leg, or tool chain must not be represented as unrelated free bodies.

## Preregistered construction

For Round 621, represent a fixed-base tree with canonical link and joint identities,
joint type/axis, parent-child transforms, inertial parameters, position/velocity
state, limits, damping, actuator effort, and contact attachments. Construct the
generalized mass matrix, bias/gravity terms, joint/contact Jacobians, and one bounded
constrained update. Emit link poses/twists, joint state, actuator/constraint impulses,
contact receipts, conservation/work balance, uncertainty, and immutable lineage.

## Gates

1. A zero-joint mechanism reduces to the applicable ABI v267 rigid-body contact step.
2. A one-link pendulum matches an independent analytical acceleration/energy fixture.
3. A two-link arm matches independently computed mass-matrix and bias terms and is
   invariant to declared link storage order.
4. A commanded two-link reach changes the end-effector state causally while joint
   limits and effort bounds remain satisfied or produce explicit abstention.
5. A contacting arm/support challenge solves joint and contact constraints together;
   removing contact or changing actuator effort changes the predicted branch.
6. Fixed-base reaction/work receipts close in applicable regimes. Floating-base
   linear/angular momentum is explicitly deferred, without credit, to Round 622.
7. Replay, time, proper rigid-frame transformation, joint-axis sign convention,
   quaternion sign, step refinement, and uncertainty monotonicity pass.
8. Cycles, disconnected links, invalid inertia, inconsistent transforms, duplicate
   identities, limit violations, solver nonconvergence, malformed values, tampering,
   capacity overflow, and aliases fail atomically or return explicit unresolved.
9. Strict build, installed C consumer, metadata/header parity, predecessor chain, and
   full regression gates pass.

## Claim boundary

This round targets bounded fixed-base rigid articulated dynamics with unilateral
contact. It will not establish floating-base articulated evolution, deformable
bodies, learned inertial/contact parameters, calibrated
probability, arbitrary robot families, arbitrary long-horizon stability, safety
certification, real-time control, hardware validation, controller authority, or
execution.
