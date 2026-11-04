# Round 630 plan: Gazebo Harmonic ROS 2 closed-loop embodiments

Status: preregistered before implementation on 2026-08-17

## Question

Can the sealed Round 629 typed ROS 2 lifecycle drive and observe two materially
different bodies inside the maintained Gazebo Harmonic physics engine, close reach
and push tasks from measured simulator state, and retain fail-closed safety semantics
without replacing physics or transport with a repository-owned mock?

## Frozen environment and claim boundary

- Base runtime: the exact Round 629 `ros:jazzy-ros-base` Linux/amd64 digest
  `sha256:1dfbed5c7ae2dcbe90f8689476adaac21c8da866738f44dec45c01669d91c40b`.
- Required ROS/Gazebo packages are pinned to the discovered Jazzy binary versions:
  `ros-jazzy-ros-gz-sim=1.0.22-1noble.20260615.173223`,
  `ros-jazzy-ros-gz-bridge=1.0.22-1noble.20260615.142443`, and
  `ros-jazzy-ros-gz-interfaces=1.0.22-1noble.20260615.112415`.
- Gazebo must run as a separate headless server. State and action must cross actual
  Gazebo Transport, `ros_gz_bridge`, ROS 2, and DDS boundaries. A Python integrator,
  prerecorded trace, direct state mutation, or PyBullet substitution cannot pass.
- Both endpoints remain virtual. This round cannot claim HIL, a vendor driver,
  fieldbus timing, a real robot, sim-to-real accuracy, safety certification, hard real
  time, or physical execution authority.

## Frozen tasks and embodiments

1. `arm6_gripper`: a six-revolute-joint serial arm plus gripper channel must execute
   a bounded joint-space reach while reporting measured joint state, link pose, contact,
   command, acknowledgement, and terminal outcome.
2. `mobile_manipulator`: a differential mobile base plus manipulator/gripper channels
   must approach and push a free rigid object to a bounded goal region while reporting
   measured base, joint, object, and contact state.

The bodies must have distinct topology, inertial parameters, actuation mappings, and
task success conditions. Configuration may differ; lifecycle semantics may not fork.

## Ten seal gates

1. **Pinned maintained engine:** build a reproducible derived image, record exact
   package versions, Gazebo version, physics backend, loaded systems, process graph,
   image identity, and package-manifest hash.
2. **Independent embodiment models:** validate both SDF models, topology, positive
   mass/inertia, joint limits, collision geometry, sensors, and declared SI frames.
3. **Real dual transport:** prove every accepted state and action crosses Gazebo
   Transport, `ros_gz_bridge`, ROS 2/DDS, and generated Round 629 interfaces with
   introspected publishers/subscribers and no bypass channel.
4. **Closed lifecycle:** complete at least 32 consecutive measured-state-to-proposal-
   to-command-to-acknowledgement-to-outcome cycles per embodiment with exact receipt
   lineage, monotonic simulator time, and zero stale-cycle acceptance.
5. **Reach and push outcomes:** the arm reaches its preregistered joint/pose tolerance;
   the mobile embodiment moves the free object into its goal region through measured
   contact while respecting joint, speed, effort, workspace, and collision bounds.
6. **Independent physical audit:** reconstruct joint kinematics, object displacement,
   impulse/work sign, momentum/energy bounds, and nonpenetration from raw Gazebo state;
   refinement and an independent analytic oracle must bound declared discrepancies.
7. **Time/refinement robustness:** fixed-step replay is deterministic; halving the
   step preserves success and shows the declared convergence trend; time-origin,
   message-order, and bounded launch-delay transformations preserve semantics.
8. **Safety and fault containment:** shadow mode dispatches zero actuation; malformed,
   nonfinite, stale, duplicate, out-of-envelope, bridge-loss, simulator-hang, and
   simulator-exit cases latch typed hold with no further non-hold command.
9. **Reset and cross-embodiment isolation:** reset renews epoch and receipts, excludes
   stale bridge/Gazebo samples, restores initial state within tolerance, and prevents
   commands or state from one embodiment/session entering the other.
10. **Packaging and regression:** source and installed runs agree, all raw evidence is
    independently audited, strict host and clean-container builds pass, Round 624,
    628, and 629 predecessor gates remain green, and the complete registered suite
    passes.

## Mandatory evidence

- Derived-image recipe, package lock, runtime/version/plugin inventory, and hashes.
- SDF models and validation report for both embodiments.
- Raw Gazebo, bridge, ROS graph/QoS, state, action, contact, process, and exit receipts.
- Nominal, task, refinement, transformation, reset/isolation, shadow, and adversarial
  audit JSON with deterministic identities.
- Explicit `physical_execution_authorized: false` in every authority-bearing record.

## Falsification conditions

The round fails if either task succeeds through direct pose/state mutation, any state
or action bypasses the real bridge chain, a task is judged from commanded rather than
measured state, a collision/contact claim lacks engine evidence, reset accepts a stale
sample, a fault permits later actuation, refinement contradicts the declared numerical
trend, the installed package cannot reproduce the run, or predecessor behavior regresses.
