# Round 623 plan: independent floating-articulated physics-engine validation

Status: sealed on 2026-08-17  
Subject ABI: v269  
Independent engine: PyBullet DIRECT

## Objective

Test the sealed floating-base articulated reasoning transition against a separately
executing physics engine that owns its own multibody integration and contact solve.
The comparison must expose domain disagreement rather than tune either implementation
until their outputs appear identical.

## Construction

Create a frozen, unit-bearing scenario protocol shared only as data. A native ABI
v269 scenario runner will evaluate the reasoning transition. A separate Python
process will construct equivalent PyBullet multibodies from the protocol, run in
DIRECT mode, and return measured base, joint, link, contact, momentum, and energy
observables. The evaluator will compare declared quantities using preregistered exact,
convergence, sign, interval, and decision-equivalence gates. The PyBullet process may
not import or call WorldModel implementation code.

## Gates

1. Process and implementation independence are demonstrated: the external engine
   runs separately, owns integration/contact, and consumes only the frozen protocol.
2. A free floating base matches analytical translation and torque-free/forced
   rotation within the declared discretization tolerance.
3. Floating one-prismatic and one-revolute mechanisms exhibit the same independently
   derived base-joint coupling signs, momentum balance, and refinement trend as ABI
   v269; measured magnitudes must fall within preregistered intervals.
4. A supported floating two-link mechanism changes both base and terminal-link
   futures when support is removed in both systems.
5. One- and two-contact cases satisfy nonpenetration and unilateral normal response;
   a sliding case dissipates tangential speed within the Coulomb cone in both systems.
6. Proper rigid-frame, joint-axis sign, link/contact ordering, and timestep-refinement
   comparisons preserve physical conclusions rather than array representation.
7. Every compared quantity carries explicit units, frames, timestamps, embodiment,
   model/scenario identity, engine settings, and source hashes.
8. Engine timeout/crash, malformed or nonfinite output, stale/mismatched identity,
   unsupported features, and tolerance failure abstain or fail atomically. No result
   authorizes controller execution.
9. The external run is byte-reproducible where deterministic ordering permits;
   strict build, installed-package scenario runner, focused validation, predecessor
   ABI v269 tests, and the complete regression suite pass.

## Claim boundary

This round can establish independent third-party virtual-physics agreement for a
small frozen family of floating rigid mechanisms. It cannot establish real hardware,
hardware-in-the-loop, ROS 2 transport, real sensors, calibrated robot parameters,
real-time guarantees, safety integrity, controller authority, arbitrary URDFs,
deformables, learned dynamics, or broad sim-to-real generalization.
