# Round 310 preregistration: extent-derived rotation-state estimation

## Identifiability and representation

Estimate orientation and angular velocity only when the SPD extent tensor has
three sufficiently separated eigenvalues. Near-spherical or axis-degenerate
objects must emit `rotation_unidentifiable` rather than invent an orientation.

For identifiable tensors, eigendecomposition is ambiguous under proper signed
axis permutations. Enumerate the 24 proper cube symmetries and select the
orientation minimizing geodesic distance to the predicted prior orientation.
Estimate the world angular velocity from

`omega = Log(R_k R_{k-1}^T) / dt`,

and propagate an angular covariance that includes extent uncertainty, timestep,
and process noise. During occlusion, advance orientation with the exponential map
and grow covariance; contract uncertainty on reacquisition.

## Acceptance gates

1. Reject malformed timestamps, SPD tensors, uncertainty, axis-separation policy,
   angular process policy, and duplicate identities.
2. Recover constant angular velocities about multiple world axes within declared
   error without sign-flip spikes.
3. Preserve persistent orientation continuity and positive determinant.
4. Emit explicit unidentifiable status for spherical and axis-degenerate extents.
5. Grow angular covariance during occlusion and contract it on reacquisition.
6. Preserve exact replay under observation reversal and deterministic symmetry
   selection.
7. Preserve rigid-frame covariance of orientation, angular velocity, and angular
   covariance.
8. Emit the exact Round 309 rotating-ellipsoid belief contract and reconstruct
   the authoritative extent tensor.
9. Drive rotation-aware abstention for a collision missed by frozen geometry,
   using estimated—not hand-authored—angular velocity.
10. Preserve retirement, isolation, hashes, and nongranting authority.

Passing establishes rotation-state estimation for persistently visible,
axis-distinct ellipsoids under the declared observation model. It does not
establish symmetry breaking for indistinguishable shapes, angular acceleration,
partial-view reconstruction, arbitrary deforming objects, hardware safety, or
authority.
