# Round 309 preregistration: rotating-ellipsoid swept-volume safety

## Conservative rotational enclosure

Extend ellipsoid beliefs with angular velocity and uncertainty. Partition each
control interval into a declared finite number of slices. For each slice,
evaluate the orientation at its midpoint and inflate all semi-axes by the maximum
Hausdorff displacement over the half-slice:

`delta_rot = 2 a_max sin(min(pi, omega_bound * slice_dt / 2) / 2)`.

Here `omega_bound` includes angular-velocity uncertainty. The midpoint ellipsoid
plus isotropic `delta_rot` encloses every orientation attained during the slice.
Combine this with center, velocity, extent, robot-radius, and safety-margin
inflation, then apply exact relative-segment quadratic minimization per slice.

## Acceptance gates

1. Reject malformed angular velocity/covariance, slice count, orientations, and
   all inherited geometry contracts.
2. Match analytic zero-rotation reduction to Round 307.
3. Demonstrate monotonic conservatism as angular uncertainty or slice duration
   increases.
4. Detect a rotating long-axis collision missed by a frozen-orientation model.
5. Demonstrate convergence of certified margin as slice count increases.
6. Certify all retained actions in every scenario and every time slice.
7. Preserve six 20-step rotating-obstacle rollouts without hidden collision or
   infeasibility.
8. Preserve order, replay, rigid-frame covariance, and physical-wrench semantics.
9. Preserve unsafe/physics abstention, exact declared work, isolation, and hashes.
10. Keep all outputs proposal-only and nongranting.

Passing establishes conservative finite-scenario safety for constant-angular-
velocity ellipsoid beliefs over one control interval. It does not establish
angular acceleration, arbitrary deforming/nonconvex geometry, partial-view
rotation estimation, long-horizon prediction, latency robustness, hardware
safety, or authority.
