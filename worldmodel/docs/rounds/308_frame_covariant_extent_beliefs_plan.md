# Round 308 preregistration: frame-covariant ellipsoid extent beliefs

## Representation

Estimate obstacle extent as a symmetric positive-definite world tensor

`E = R diag(a^2) R^T`,

rather than treating eigenvector signs or sorted axis labels as persistent
physical identities. `E` transforms covariantly as `E' = Q E Q^T`; its
eigendecomposition is performed only at the downstream contract boundary.

## Observation and update

Each noncontact extent observation contains a center-referenced point set with
measurement covariance. Estimate an instantaneous tensor from the centered
second moment using a declared sampling-design scale, project it to SPD with a
strict positive eigenvalue floor, and fuse it with the persistent tensor in
log-Euclidean coordinates. Track center/velocity using the accepted Gaussian
motion logic; propagate tensor uncertainty during occlusion and contract it on
reacquisition.

## Acceptance gates

1. Reject malformed point sets, sampling scales, timestamps, identities,
   covariance, degeneracy, and tracker policies.
2. Recover sealed ellipsoid tensors and semi-axis lengths within declared error.
3. Preserve two identities and SPD tensors through shuffled observations and
   bounded occlusion.
4. Grow extent uncertainty during occlusion and contract it on reacquisition.
5. Preserve exact replay under observation reversal.
6. Preserve rigid-frame covariance of centers, velocities, motion covariance,
   and extent tensors without comparing eigenvector signs.
7. Emit valid orientation/axis beliefs deterministically at the Round 307
   boundary and reconstruct the same tensor.
8. Drive an oriented-ellipsoid intervention from estimated—not hand-authored—
   extent.
9. Preserve retirement, isolation, bounded work, and source hashes.
10. Keep every estimator and safety output proposal-only and nongranting.

Passing establishes finite-sequence ellipsoid extent estimation for the declared
point-sampling model. It does not establish raw sensor reconstruction, partial-
view identifiability, arbitrary shapes, rotating-obstacle dynamics, crowded data
association, hardware safety, or authority.
